"""Made-up data with answers worked out by hand."""
from pathlib import Path

import pandas as pd

from src import config


def make_tables():
    T = " 00:00:00"
    orders = [  # id, status, purchase, approved, carrier, delivered, promised
        ("O1", "delivered", "2024-01-01", "2024-01-01", "2024-01-03", "2024-01-10", "2024-01-10"),
        ("O2", "delivered", "2024-01-02", "2024-01-02", "2024-01-04", "2024-01-11", "2024-01-10"),
        ("O3", "canceled", "2024-01-03", "2024-01-03", None, None, "2024-01-12"),
        ("O4", "delivered", "2024-01-04", "2024-01-04", "2024-01-05", "2024-01-08", "2024-01-10"),
        ("O5", "delivered", "2024-01-05", "2024-01-05", "2024-01-06", None, "2024-01-15"),
        ("O6", "delivered", "2024-01-10", "2024-01-10", "2024-01-10", "2024-01-09", "2024-01-20"),
        ("O7", "delivered", "2024-02-01", "2024-02-03", "2024-02-02", "2024-02-20", "2024-02-10"),
        ("O8", "delivered", "2024-02-05", "2024-02-06", "2024-02-08", "2024-03-27", "2024-02-16"),
    ]
    columns = config.TABLES["orders"][1]
    orders = pd.DataFrame(
        [[o[0], "C" + o[0][1], o[1], *[d + T if d else None for d in o[2:]]] for o in orders],
        columns=columns)

    def frame(name, rows):
        return pd.DataFrame(rows, columns=config.TABLES[name][1])

    return {
        "orders": orders,
        "items": frame("items", [
            ["O1", "1", "P1", "S1", "100", "10"], ["O2", "1", "P1", "S1", "50", "5"],
            ["O2", "2", "P2", "S2", "150", "15"], ["O7", "1", "P3", "S2", "80", "12"],
            ["O8", "1", "P2", "S1", "300", "30"]]),
        "customers": frame("customers", [
            [f"C{i}", f"U{i}", "São Paulo", "SP" if i < 7 else "RJ"] for i in range(1, 9)]),
        "sellers": frame("sellers", [["S1", "Campinas", "SP"], ["S2", "Betim", "MG"]]),
        "reviews": frame("reviews", [
            ["R1", "O1", "5", "2024-01-11" + T, "2024-01-12" + T],
            ["R2a", "O2", "2", "2024-01-11" + T, "2024-01-12" + T],
            ["R2b", "O2", "4", "2024-01-14" + T, "2024-01-15" + T],
            ["R7", "O7", "1", "2024-02-21" + T, "2024-02-22" + T],
            ["R8", "O8", "2", "2024-03-28" + T, "2024-03-29" + T]]),
        "products": frame("products", [["P1", "moveis"], ["P2", "informatica"], ["P3", "sem_traducao"]]),
        "translation": frame("translation", [["moveis", "furniture"], ["informatica", "computers"]]),
    }


def write_csvs(folder, tables=None, encoding="utf-8"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in (tables or make_tables()).items():
        data.to_csv(folder / config.TABLES[name][0], index=False, encoding=encoding)
    return folder
