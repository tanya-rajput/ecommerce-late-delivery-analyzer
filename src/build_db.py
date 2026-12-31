"""Build data/processed/delivery.db.  Run: python -m src.build_db"""
import logging
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from src import config
from src.load_data import DataError, load_all
from src.logging_setup import setup_logging
from src.validate import DATE_COLUMNS, clean

log = logging.getLogger("delivery.build")


def run_script(connection, sql, params):
    """Run statements one by one so named parameters work."""
    statement = ""
    for line in sql.splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            connection.execute(statement, params if ":" in statement else {})
            statement = ""


def build(raw_dir=config.RAW_DIR, db_path=config.DB_PATH):
    db_path = Path(db_path)
    log.info("Build started")
    tables, warnings = load_all(raw_dir)
    tables, quality = clean(tables)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = db_path.with_suffix(".tmp")
    temp_path.unlink(missing_ok=True)
    try:
        with closing(sqlite3.connect(temp_path)) as con:
            run_script(con, (config.SQL_DIR / "01_schema.sql").read_text(encoding="utf-8"), {})
            for name, frame in tables.items():
                frame = frame.copy()
                for column in DATE_COLUMNS.get(name, []):
                    frame[column] = frame[column].dt.strftime("%Y-%m-%d %H:%M:%S")
                frame.to_sql(f"stg_{name}", con, index=False)
            run_script(con, (config.SQL_DIR / "02_order_facts.sql").read_text(encoding="utf-8"),
                       {"extreme_days": config.EXTREME_DAYS})
            con.executemany("INSERT INTO quality VALUES (?, ?, ?)",
                            quality + [("Warning: " + w, "", 0) for w in warnings])
            con.execute("INSERT INTO meta VALUES ('schema_version', ?)", (config.SCHEMA_VERSION,))
            for name in tables:
                con.execute(f"DROP TABLE stg_{name}")  # fixed names from config
            con.commit()
            con.execute("VACUUM")

            expected = next(v for s, n, v in quality if n == "Eligible orders")
            actual = con.execute("SELECT COUNT(*) FROM order_facts").fetchone()[0]
            if actual != expected:
                raise DataError(f"Check failed: SQL has {actual} eligible orders, pandas has {expected}.")
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise DataError("Database integrity check failed.")
        os.replace(temp_path, db_path)  # old database stays until this point
    finally:
        temp_path.unlink(missing_ok=True)

    size_mb = db_path.stat().st_size / 1_000_000
    log.info("Build finished: %d eligible orders, %.1f MB", actual, size_mb)
    if size_mb > config.MAX_DB_MB:
        log.warning("Database is over %d MB", config.MAX_DB_MB)
    return actual, size_mb


if __name__ == "__main__":
    setup_logging()
    try:
        orders, size = build()
        print(f"OK: {orders} eligible orders, database {size:.1f} MB")
    except DataError as error:
        log.error(str(error))
        sys.exit(1)
    except Exception:
        log.exception("Build failed. The old database was not changed. See logs/app.log")
        sys.exit(1)
