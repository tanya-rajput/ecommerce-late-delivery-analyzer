"""Read the raw CSV files as text, with clear errors."""
import logging
from pathlib import Path

import pandas as pd

from src import config

log = logging.getLogger("delivery.load")


class DataError(Exception):
    """A problem the user can fix."""


def read_csv(path: Path):
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, dtype=str, encoding=encoding), encoding
        except UnicodeDecodeError:
            continue
        except pd.errors.EmptyDataError:
            raise DataError(f"{path.name} is empty. Download it again.")
        except pd.errors.ParserError as exc:
            raise DataError(f"{path.name} could not be read: {exc}. Download it again.")
    raise DataError(f"{path.name} has an unreadable encoding. Download it again.")


def load_all(raw_dir=config.RAW_DIR):
    raw_dir = Path(raw_dir)
    if not raw_dir.is_dir():
        raise DataError(f"Folder {raw_dir} is missing. Create it and add the Olist CSV files.")
    tables, warnings = {}, []
    for name, (filename, columns, _) in config.TABLES.items():
        path = raw_dir / filename
        if not path.is_file():
            raise DataError(f"Missing file {filename}. Put it in {raw_dir}.")
        frame, encoding = read_csv(path)
        frame.columns = [str(c).strip() for c in frame.columns]
        missing = [c for c in columns if c not in frame.columns]
        if missing:
            raise DataError(f"{filename} is missing column(s): {', '.join(missing)}.")
        if frame.empty:
            raise DataError(f"{filename} has a header but no data rows.")
        if encoding != "utf-8-sig":
            warnings.append(f"{filename} was read using {encoding} encoding.")
        extra = [c for c in frame.columns if c not in columns]
        if extra and name != "products":  # the real products file has extra columns
            warnings.append(f"{filename}: ignored extra column(s) {', '.join(extra)}.")
        tables[name] = frame[columns].copy()
        log.info("Loaded %s: %d rows", filename, len(frame))
    for message in warnings:
        log.warning(message)
    return tables, warnings
