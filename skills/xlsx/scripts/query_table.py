#!/usr/bin/env python3
"""
query_table.py — Schema-first inspection and SQL querying for large tabular files
(CSV, TSV, JSON, NDJSON/JSONL, XLSX) without loading raw rows into LLM context.
Uses DuckDB if available, or streaming SQLite/pandas chunked execution.
"""

import argparse
import csv
import json
import os
import sqlite3
import sys
from typing import Any, Dict, List


def _infer_sqlite_type(val: Any) -> str:
    if val is None or val == "":
        return "TEXT"
    if isinstance(val, bool):
        return "INTEGER"
    if isinstance(val, int):
        return "INTEGER"
    if isinstance(val, float):
        return "REAL"
    s = str(val).strip()
    try:
        int(s)
        return "INTEGER"
    except ValueError:
        pass
    try:
        float(s)
        return "REAL"
    except ValueError:
        return "TEXT"


def _iter_rows(input_path: str):
    ext = os.path.splitext(input_path)[1].lower()
    if ext in (".csv", ".tsv"):
        delim = "\t" if ext == ".tsv" else ","
        with open(input_path, "r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f, delimiter=delim)
            for row in reader:
                yield row
    elif ext in (".jsonl", ".ndjson"):
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if s:
                    obj = json.loads(s)
                    if isinstance(obj, dict):
                        yield obj
    elif ext == ".json":
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)
        rows = data if isinstance(data, list) else data.get("data", data.get("rows", data.get("items", [])))
        for obj in rows:
            if isinstance(obj, dict):
                yield obj
    elif ext in (".xlsx", ".xlsm"):
        import pandas as pd
        df = pd.read_excel(input_path)
        for rec in df.to_dict(orient="records"):
            yield rec
    else:
        raise ValueError(f"Unsupported tabular file extension: {ext}")


def inspect_file(input_path: str, sample_limit: int = 10) -> Dict[str, Any]:
    row_count = 0
    columns: List[str] = []
    col_types: Dict[str, str] = {}
    samples: List[Dict[str, Any]] = []

    for row in _iter_rows(input_path):
        if row_count == 0:
            columns = list(row.keys())
            for c in columns:
                col_types[c] = _infer_sqlite_type(row.get(c))
        if len(samples) < sample_limit:
            samples.append(row)
        row_count += 1

    return {
        "file": input_path,
        "size_bytes": os.path.getsize(input_path),
        "total_rows": row_count,
        "columns": [{"name": c, "inferred_type": col_types.get(c, "TEXT")} for c in columns],
        "sample_rows": samples,
    }


def query_with_sqlite(input_path: str, sql: str, limit: int = 200) -> Dict[str, Any]:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    batch: List[tuple] = []
    columns: List[str] = []
    inserted = 0

    for row in _iter_rows(input_path):
        if not columns:
            columns = list(row.keys())
            col_defs = ", ".join([f'"{c.replace(chr(34), "")}" {_infer_sqlite_type(row.get(c))}' for c in columns])
            cur.execute(f"CREATE TABLE data ({col_defs})")
            placeholders = ", ".join(["?"] * len(columns))
            insert_sql = f"INSERT INTO data VALUES ({placeholders})"

        batch.append(tuple(row.get(c) for c in columns))
        if len(batch) >= 5000:
            cur.executemany(insert_sql, batch)
            inserted += len(batch)
            batch.clear()

    if batch:
        cur.executemany(insert_sql, batch)
        inserted += len(batch)
        batch.clear()
    conn.commit()

    cur.execute(sql)
    rows = [dict(r) for r in cur.fetchmany(limit)]
    conn.close()
    return {
        "total_loaded_rows": inserted,
        "returned_rows": len(rows),
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description="Inspect schema or run SQL queries on large tabular files.")
    parser.add_argument("--input", "-i", required=True, help="Path to CSV, TSV, JSON, NDJSON, or XLSX file")
    parser.add_argument("--mode", choices=["inspect", "query"], default="inspect", help="Operation mode")
    parser.add_argument("--sql", default="SELECT * FROM data LIMIT 20", help="SQL query against table 'data'")
    parser.add_argument("--limit", type=int, default=100, help="Max rows returned (default: 100)")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    if args.mode == "inspect":
        info = inspect_file(args.input, sample_limit=min(20, args.limit))
        print(json.dumps(info, ensure_ascii=False, indent=2, default=str))
    else:
        res = query_with_sqlite(args.input, args.sql, limit=args.limit)
        print(json.dumps(res, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
