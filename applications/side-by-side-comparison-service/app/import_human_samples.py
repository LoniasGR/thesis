"""Import human-evaluation sample JSON into a SQLite database."""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
from typing import Any


FIELDS = (
    "uuid",
    "dialogue",
    "goal",
    "smart_suggestion",
    "random_suggestion",
    "popularity_suggestion",
    "llm_suggestion",
    "choice",
    "choice_reason",
)

CREATE_DIALOGUES_TABLE = """
CREATE TABLE IF NOT EXISTS dialogues (
    uuid VARCHAR NOT NULL PRIMARY KEY,
    dialogue VARCHAR NOT NULL,
    goal VARCHAR NOT NULL,
    smart_suggestion VARCHAR,
    random_suggestion VARCHAR,
    popularity_suggestion VARCHAR,
    llm_suggestion VARCHAR,
    choice VARCHAR,
    choice_reason VARCHAR
)
"""


def parse_args() -> argparse.Namespace:
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source",
        nargs="?",
        type=Path,
        default=script_dir / "human_evaluation_samples.json",
        help="sample JSON file (default: human_evaluation_samples.json)",
    )
    parser.add_argument(
        "database",
        nargs="?",
        type=Path,
        default=script_dir / "human_evaluation_samples.db",
        help="destination SQLite database (default: human_evaluation_samples.db)",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="drop and recreate the dialogues table before importing",
    )
    return parser.parse_args()


def load_records(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        records = json.load(handle)

    if not isinstance(records, list):
        raise ValueError("The JSON root must be an array")

    seen_uuids: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"Record {index} must be a JSON object")
        if set(record) != set(FIELDS):
            missing = sorted(set(FIELDS) - set(record))
            extra = sorted(set(record) - set(FIELDS))
            raise ValueError(
                f"Record {index} has invalid fields; missing={missing}, extra={extra}"
            )
        for field in FIELDS:
            value = record[field]
            if value is not None and not isinstance(value, str):
                raise ValueError(f"Record {index} field '{field}' must be a string or null")
        for field in ("uuid", "dialogue", "goal"):
            if not record[field]:
                raise ValueError(f"Record {index} field '{field}' cannot be empty or null")
        uuid = record["uuid"]
        if uuid in seen_uuids:
            raise ValueError(f"Duplicate UUID in record {index}: {uuid}")
        seen_uuids.add(uuid)

    return records


def import_records(
    database: Path, records: list[dict[str, Any]], replace: bool = False
) -> None:
    database.parent.mkdir(parents=True, exist_ok=True)
    placeholders = ", ".join("?" for _ in FIELDS)
    columns = ", ".join(FIELDS)
    with sqlite3.connect(database) as connection:
        if replace:
            connection.execute("DROP TABLE IF EXISTS dialogues")
        connection.execute(CREATE_DIALOGUES_TABLE)
        connection.executemany(
            f"""
            INSERT INTO dialogues ({columns})
            VALUES ({placeholders})
            ON CONFLICT(uuid) DO UPDATE SET
                dialogue = excluded.dialogue,
                goal = excluded.goal,
                smart_suggestion = excluded.smart_suggestion,
                random_suggestion = excluded.random_suggestion,
                popularity_suggestion = excluded.popularity_suggestion,
                llm_suggestion = excluded.llm_suggestion,
                choice = excluded.choice,
                choice_reason = excluded.choice_reason
            """,
            [tuple(record[field] for field in FIELDS) for record in records],
        )


def main() -> None:
    args = parse_args()
    records = load_records(args.source)
    import_records(args.database, records, args.replace)
    print(f"Imported {len(records)} dialogues into {args.database}")


if __name__ == "__main__":
    main()
