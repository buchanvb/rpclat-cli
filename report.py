"""Rendering and persistence helpers for rpclat probe results."""

import json
import sqlite3

COLUMNS = ("label", "samples", "median_ms", "p95_ms", "head", "lag", "errors")

SCHEMA = """
CREATE TABLE IF NOT EXISTS samples (
    run_at TEXT NOT NULL,
    label TEXT NOT NULL,
    url TEXT NOT NULL,
    median_ms REAL,
    p95_ms REAL,
    head INTEGER,
    lag INTEGER,
    errors INTEGER
)
"""


def format_ms(value):
    """Render a millisecond value with one decimal, or a dash when missing."""
    return "-" if value is None else format(value, ".1f")


def render_table(rows):
    """Render rows as a fixed-width text table."""
    header = ("endpoint", "n", "median", "p95", "head", "lag", "err")
    body = [
        (
            row["label"],
            str(row["samples"]),
            format_ms(row["median_ms"]),
            format_ms(row["p95_ms"]),
            str(row["head"]),
            str(row["lag"]),
            str(len(row["errors"])),
        )
        for row in rows
    ]
    widths = [
        max([len(header[i])] + [len(entry[i]) for entry in body])
        for i in range(len(header))
    ]
    lines = ["  ".join(cell.ljust(widths[i]) for i, cell in enumerate(header))]
    lines.append("  ".join("-" * width for width in widths))
    for entry in body:
        lines.append("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(entry)))
    return "\n".join(lines)


def to_json(rows, run_at):
    """Serialise one run to a JSON document."""
    payload = {"run_at": run_at, "endpoints": []}
    for row in rows:
        payload["endpoints"].append({key: row[key] for key in COLUMNS})
    return json.dumps(payload, indent=2, sort_keys=True)


def store(rows, run_at, path):
    """Persist one run to a sqlite database, creating the schema on demand."""
    with sqlite3.connect(path) as connection:
        connection.executescript(SCHEMA)
        connection.executemany(
            "INSERT INTO samples VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    run_at,
                    row["label"],
                    row["url"],
                    row["median_ms"],
                    row["p95_ms"],
                    row["head"],
                    row["lag"],
                    len(row["errors"]),
                )
                for row in rows
            ],
        )
    return path


def history(path, label):
    """Return stored median latencies for one endpoint, oldest first."""
    with sqlite3.connect(path) as connection:
        connection.executescript(SCHEMA)
        cursor = connection.execute(
            "SELECT run_at, median_ms FROM samples WHERE label = ? ORDER BY run_at",
            (label,),
        )
        return cursor.fetchall()
