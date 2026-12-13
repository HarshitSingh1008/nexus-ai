"""
NEXUS AI v4.0 — Tool 30: SQLite Database Query Tool
Inspired by OpenJarvis db_query tool.
"""

import json
from pathlib import Path
import re
import sqlite3

_READ_ONLY_PREFIXES = ("SELECT", "EXPLAIN", "PRAGMA", "DESCRIBE", "SHOW")
_WRITE_RE = re.compile(r"\b(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|TRUNCATE|ATTACH|DETACH)\b", re.I)


def _is_read_only(query: str) -> bool:
    stripped = query.strip().rstrip(";").strip()
    if not stripped:
        return False
    upper = stripped.upper()
    if any(upper.startswith(p) for p in _READ_ONLY_PREFIXES) and not _WRITE_RE.search(stripped):
        return True
    if upper.startswith("WITH") and not _WRITE_RE.search(stripped) and re.search(r"\bSELECT\b", upper):
        return True
    return False


def db_query(query: str, db_path: str = ":memory:", read_only: bool = True, max_rows: int = 100) -> str:
    """
    Execute a SQL query against a SQLite database file or :memory:.

    Args:
        query: SQL statement to execute.
        db_path: Path to SQLite database file (defaults to ":memory:").
        read_only: Enforce read-only SELECT/PRAGMA/EXPLAIN/WITH queries (default True).
        max_rows: Maximum rows returned (default 100).

    Returns:
        JSON string with keys: success, result, error.
    """
    if not query or not query.strip():
        return json.dumps({"success": False, "result": None, "error": "SQL query is required"})

    if read_only and not _is_read_only(query):
        return json.dumps({
            "success": False,
            "result": None,
            "error": "Blocked write query while read_only=True. Pass read_only=False to modify data.",
        })

    if db_path != ":memory:" and read_only and not Path(db_path).exists():
        return json.dumps({"success": False, "result": None, "error": f"Database not found: {db_path}"})

    try:
        conn = sqlite3.connect(db_path, timeout=10.0)
        try:
            cur = conn.cursor()
            cur.execute(query)
            if cur.description:
                cols = [d[0] for d in cur.description]
                rows = cur.fetchmany(max(1, min(int(max_rows), 1000)))
                records = [dict(zip(cols, r, strict=False)) for r in rows]
                return json.dumps({
                    "success": True,
                    "result": {"columns": cols, "rows": records, "row_count": len(records)},
                    "error": None,
                })
            conn.commit()
            return json.dumps({
                "success": True,
                "result": {"rowcount": cur.rowcount},
                "error": None,
            })
        finally:
            conn.close()
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
