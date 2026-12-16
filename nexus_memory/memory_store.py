"""SQLite-backed permanent memory and ephemeral session scratchpad."""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_config.settings import APP_ROOT


def _sanitize_fts_query(query: str) -> str:
    tokens = str(query or "").split()
    return " ".join(f'"{token.replace(chr(34), " ").strip()}"' for token in tokens if token.strip())


class MemoryStore:
    def __init__(self, db_path: Optional[Path] = None, tmp_dir: Optional[Path] = None):
        self.db_path = Path(db_path or APP_ROOT / "db" / "nexus_memory.db")
        self.tmp_dir = Path(tmp_dir or APP_ROOT / ".nexus_tmp")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self._active_session_file = self.tmp_dir / f"sess_{int(time.time())}_{uuid.uuid4().hex}.jsonl"
        self._active_session_file.touch(exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self) -> None:
        with closing(self._connect()) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    doc_id TEXT PRIMARY KEY,
                    collection TEXT NOT NULL,
                    document TEXT NOT NULL,
                    metadata_json TEXT DEFAULT '{}',
                    created_at REAL,
                    updated_at REAL
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS memories_bm25 USING fts5(
                    doc_id UNINDEXED, collection UNINDEXED, document
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    completed_at REAL,
                    summary TEXT DEFAULT '',
                    artifact_path TEXT DEFAULT '',
                    error TEXT DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS task_steps (
                    task_id TEXT NOT NULL,
                    step_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    status TEXT NOT NULL,
                    output_json TEXT DEFAULT '{}',
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (task_id, step_id)
                );
                CREATE TABLE IF NOT EXISTS permanent_notes (
                    note_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS routines (
                    routine_id TEXT PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT DEFAULT '',
                    trigger_phrases_json TEXT DEFAULT '[]',
                    params_schema_json TEXT DEFAULT '{}',
                    steps_json TEXT NOT NULL,
                    version INTEGER DEFAULT 1,
                    run_count INTEGER DEFAULT 0,
                    heal_count INTEGER DEFAULT 0,
                    last_run_ms REAL DEFAULT 0.0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
                    ref_id UNINDEXED, source_type UNINDEXED, title, body
                );
                """
            )

    def upsert_memory(self, doc_id: str, collection: str, document: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        now = time.time()
        meta = json.dumps(metadata or {}, ensure_ascii=False)
        with closing(self._connect()) as conn:
            conn.execute(
                "INSERT INTO memories(doc_id,collection,document,metadata_json,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?) ON CONFLICT(doc_id) DO UPDATE SET "
                "collection=excluded.collection, document=excluded.document, "
                "metadata_json=excluded.metadata_json, updated_at=excluded.updated_at",
                (doc_id, collection, document, meta, now, now),
            )
            conn.execute("DELETE FROM memories_bm25 WHERE doc_id=?", (doc_id,))
            conn.execute(
                "INSERT INTO memories_bm25(doc_id,collection,document) VALUES(?,?,?)",
                (doc_id, collection, document),
            )
        return doc_id

    def get_memory(self, doc_id: str) -> Optional[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM memories WHERE doc_id=?", (doc_id,)).fetchone()
        return self._memory_row(row) if row else None

    def delete_memory(self, doc_id: str) -> bool:
        with closing(self._connect()) as conn:
            cur = conn.execute("DELETE FROM memories WHERE doc_id=?", (doc_id,))
            conn.execute("DELETE FROM memories_bm25 WHERE doc_id=?", (doc_id,))
        return cur.rowcount > 0

    def search(self, query: str, collection: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
        terms = _sanitize_fts_query(query)
        if not terms:
            return []
        sql = "SELECT m.rowid, m.doc_id, m.collection, m.document, m.metadata_json, bm25(memories_bm25) AS score " \
              "FROM memories_bm25 f JOIN memories m ON m.doc_id=f.doc_id WHERE memories_bm25 MATCH ?"
        params: List[Any] = [terms]
        if collection:
            sql += " AND m.collection=?"
            params.append(collection)
        sql += " ORDER BY score ASC LIMIT ?"
        params.append(limit)
        with closing(self._connect()) as conn:
            rows = conn.execute(sql, params).fetchall()
        return [
            {
                "doc_id": r["doc_id"],
                "id": r["doc_id"],
                "collection": r["collection"],
                "document": r["document"],
                "metadata": json.loads(r["metadata_json"] or "{}"),
                "score": float(r["score"]),
            }
            for r in rows
        ]

    def list_collections(self) -> List[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT collection, COUNT(*) AS count FROM memories GROUP BY collection ORDER BY collection"
            ).fetchall()
        return [{"name": r["collection"], "count": r["count"], "metadata": {}} for r in rows]

    def count(self, collection: Optional[str] = None) -> int:
        with closing(self._connect()) as conn:
            if collection:
                return int(conn.execute("SELECT COUNT(*) FROM memories WHERE collection=?", (collection,)).fetchone()[0])
            return int(conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])

    def upsert_task(self, task_id: str, title: str, resource_type: str, status: str, summary: str = "", artifact_path: str = "", error: str = "") -> Dict[str, Any]:
        now = time.time()
        completed = now if status.lower() in ("done", "completed", "failed", "cancelled") else None
        with closing(self._connect()) as conn:
            conn.execute(
                "INSERT INTO tasks(task_id,title,resource_type,status,created_at,updated_at,completed_at,summary,artifact_path,error) "
                "VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(task_id) DO UPDATE SET "
                "title=excluded.title,resource_type=excluded.resource_type,status=excluded.status,"
                "updated_at=excluded.updated_at,completed_at=excluded.completed_at,summary=excluded.summary,"
                "artifact_path=excluded.artifact_path,error=excluded.error",
                (task_id, title, resource_type, status, now, now, completed, summary, artifact_path, error),
            )
            conn.execute("DELETE FROM memory_fts WHERE ref_id=?", (task_id,))
            conn.execute(
                "INSERT INTO memory_fts(ref_id,source_type,title,body) VALUES(?,?,?,?)",
                (task_id, "task", title, summary),
            )
        return self.get_task(task_id)

    async def run_step(self, task_id: str, step_id: str, idempotency_key: str, fn):
        """Run a task step once, replaying successful JSON output from SQLite."""
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT idempotency_key,status,output_json FROM task_steps "
                "WHERE task_id=? AND step_id=?",
                (task_id, step_id),
            ).fetchone()
        if row and row["status"] == "succeeded" and row["idempotency_key"] == idempotency_key:
            try:
                return json.loads(row["output_json"] or "{}")
            except Exception:
                pass

        try:
            result = await fn() if hasattr(fn, "__await__") or __import__("inspect").iscoroutinefunction(fn) else await __import__("asyncio").to_thread(fn)
            try:
                encoded = json.dumps(result, ensure_ascii=False)
            except Exception:
                encoded = json.dumps(str(result), ensure_ascii=False)
            status = "succeeded"
        except Exception as exc:
            encoded = json.dumps({"error": str(exc)}, ensure_ascii=False)
            status = "failed"
            result = {"error": str(exc)}
        with closing(self._connect()) as conn:
            conn.execute(
                "INSERT INTO task_steps(task_id,step_id,idempotency_key,status,output_json,updated_at) "
                "VALUES(?,?,?,?,?,?) ON CONFLICT(task_id,step_id) DO UPDATE SET "
                "idempotency_key=excluded.idempotency_key,status=excluded.status,"
                "output_json=excluded.output_json,updated_at=excluded.updated_at",
                (task_id, step_id, idempotency_key, status, encoded, time.time()),
            )
        if status == "failed":
            raise RuntimeError(result["error"])
        return result

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return dict(row) if row else None

    def get_task_steps(self, task_id: str) -> List[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM task_steps WHERE task_id=? ORDER BY updated_at ASC, step_id ASC",
                (task_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def record_task_step(
        self,
        task_id: str,
        step_index: int,
        tool_name: str,
        status: str,
        detail: str = "",
        output_payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        now = time.time()
        step_id = f"s{step_index}_{tool_name}"
        payload = output_payload if output_payload is not None else {"tool": tool_name, "detail": detail}
        with closing(self._connect()) as conn:
            conn.execute(
                "INSERT INTO task_steps(task_id, step_id, idempotency_key, status, output_json, updated_at) "
                "VALUES(?,?,?,?,?,?) ON CONFLICT(task_id, step_id) DO UPDATE SET "
                "status=excluded.status, output_json=excluded.output_json, updated_at=excluded.updated_at",
                (task_id, step_id, f"{task_id}:{step_id}", status, json.dumps(payload, ensure_ascii=False), now),
            )

    def save_routine(
        self,
        *,
        routine_id: str,
        name: str,
        description: str = "",
        trigger_phrases: Optional[List[str]] = None,
        params_schema: Optional[Dict[str, Any]] = None,
        steps: List[Dict[str, Any]],
        version: Optional[int] = None,
        heal_count: Optional[int] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        trig_json = json.dumps(trigger_phrases or [], ensure_ascii=False)
        schema_json = json.dumps(params_schema or {}, ensure_ascii=False)
        steps_json = json.dumps(steps or [], ensure_ascii=False)
        with closing(self._connect()) as conn:
            existing = conn.execute("SELECT * FROM routines WHERE name=?", (name,)).fetchone()
            if existing:
                new_ver = int(version if version is not None else (existing["version"] + 1))
                new_heal = int(heal_count if heal_count is not None else existing["heal_count"])
                conn.execute(
                    "UPDATE routines SET description=?, trigger_phrases_json=?, params_schema_json=?, "
                    "steps_json=?, version=?, heal_count=?, updated_at=? WHERE name=?",
                    (description, trig_json, schema_json, steps_json, new_ver, new_heal, now, name),
                )
            else:
                conn.execute(
                    "INSERT INTO routines(routine_id, name, description, trigger_phrases_json, params_schema_json, "
                    "steps_json, version, run_count, heal_count, last_run_ms, created_at, updated_at) "
                    "VALUES(?,?,?,?,?,?,?,0,0,0.0,?,?)",
                    (routine_id, name, description, trig_json, schema_json, steps_json, int(version or 1), now, now),
                )
            row = conn.execute("SELECT * FROM routines WHERE name=?", (name,)).fetchone()
        return dict(row) if row else {}

    def get_routine(self, name: str) -> Optional[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM routines WHERE name=?", (name,)).fetchone()
        return dict(row) if row else None

    def list_routines(self) -> List[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT * FROM routines ORDER BY updated_at DESC, name ASC").fetchall()
        return [dict(r) for r in rows]

    def delete_routine(self, name: str) -> bool:
        with closing(self._connect()) as conn:
            cur = conn.execute("DELETE FROM routines WHERE name=?", (name,))
            return cur.rowcount > 0

    def record_routine_run(self, name: str, duration_ms: float, healed: bool = False) -> None:
        now = time.time()
        with closing(self._connect()) as conn:
            conn.execute(
                "UPDATE routines SET run_count = run_count + 1, "
                "heal_count = heal_count + ?, last_run_ms = ?, updated_at = ? WHERE name=?",
                (1 if healed else 0, float(duration_ms), now, name),
            )

    def get_active_tasks(self) -> List[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM tasks WHERE LOWER(status) NOT IN ('done','completed','failed','cancelled') "
                "ORDER BY updated_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def recall_tasks(self, query: str = "", hours_back: Optional[float] = None, limit: int = 20) -> List[Dict[str, Any]]:
        if query:
            query = _sanitize_fts_query(query)
            with closing(self._connect()) as conn:
                rows = conn.execute(
                    "SELECT t.* FROM memory_fts f JOIN tasks t ON t.task_id=f.ref_id "
                    "WHERE f.source_type='task' AND memory_fts MATCH ? LIMIT ?",
                    (query, limit),
                ).fetchall()
            return [dict(r) for r in rows]
        cutoff = time.time() - float(hours_back or 24 * 365 * 100) * 3600
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM tasks WHERE updated_at>=? ORDER BY updated_at DESC LIMIT ?",
                (cutoff, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def recall_permanent(self, query: str = "", limit: int = 20) -> List[Dict[str, Any]]:
        if query:
            query = _sanitize_fts_query(query)
            with closing(self._connect()) as conn:
                rows = conn.execute(
                    "SELECT n.* FROM memory_fts f JOIN permanent_notes n ON n.note_id=f.ref_id "
                    "WHERE f.source_type='note' AND memory_fts MATCH ? LIMIT ?",
                    (query, limit),
                ).fetchall()
            return [dict(r) for r in rows]
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM permanent_notes ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def add_permanent_note(self, content: str, category: str = "fact", session_id: str = "") -> Dict[str, Any]:
        note_id = uuid.uuid4().hex
        now = time.time()
        with closing(self._connect()) as conn:
            conn.execute(
                "INSERT INTO permanent_notes(note_id,session_id,created_at,category,content) VALUES(?,?,?,?,?)",
                (note_id, session_id or "unknown", now, category, content),
            )
            conn.execute(
                "INSERT INTO memory_fts(ref_id,source_type,title,body) VALUES(?,?,?,?)",
                (note_id, "note", category, content),
            )
        return {"note_id": note_id, "category": category, "content": content}

    def prune_old_artifacts(self, max_age_hours: float = 48.0) -> int:
        cutoff = time.time() - float(max_age_hours) * 3600
        removed = 0
        for path in self.tmp_dir.iterdir():
            if path.is_file() and path.stat().st_mtime <= cutoff:
                try:
                    path.unlink()
                    removed += 1
                except OSError:
                    pass
        return removed

    def log_session_event(self, kind: str, content: str, meta: Optional[Dict[str, Any]] = None) -> None:
        event = {"ts": time.time(), "kind": kind, "content": content, "meta": meta or {}}
        with open(self._active_session_file, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")

    def search_current_session(self, query: str = "", limit: int = 15) -> List[Dict[str, Any]]:
        if not self._active_session_file.exists():
            return []
        needle = (query or "").lower().strip()
        matches: List[Dict[str, Any]] = []
        with open(self._active_session_file, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    event = json.loads(line)
                except Exception:
                    continue
                hay = f"{event.get('kind','')} {event.get('content','')}".lower()
                if not needle or needle in hay:
                    matches.append(event)
        return matches[-limit:] if limit else matches

    async def distill_and_delete_session(self, llm_router: Any = None, target_file: Optional[Path] = None) -> bool:
        path = Path(target_file or self._active_session_file)
        if not path.exists():
            return False
        try:
            text = path.read_text(encoding="utf-8", errors="replace")[-45000:]
            if not text.strip():
                path.unlink(missing_ok=True)
                return True
            if llm_router is None:
                try:
                    from nexus_brain.llm_router import get_llm_router
                    llm_router = get_llm_router()
                except Exception:
                    llm_router = None
            if llm_router is None:
                return False
            prompt = (
                "Distill this transcript into a concise JSON array of durable items only. "
                'Use [{"category":"task|preference|fact|todo","content":"..."}]. '
                "Return JSON only.\n\n" + text
            )
            try:
                result = await llm_router.generate(
                    [{"role": "user", "content": prompt}],
                    temperature=0.1,
                    max_tokens=1200,
                    response_format={"type": "json_object"},
                    role="fast",
                )
                raw = getattr(result, "content", result)
                parsed = json.loads(str(raw).strip())
                if isinstance(parsed, dict):
                    parsed = parsed.get("items") or parsed.get("notes") or []
                if not isinstance(parsed, list):
                    parsed = []
                for item in parsed:
                    if isinstance(item, dict) and item.get("content"):
                        category = str(item.get("category") or "fact").lower()
                        if category not in ("task", "preference", "fact", "todo"):
                            category = "fact"
                        self.add_permanent_note(str(item["content"]), category, path.stem)
                path.unlink(missing_ok=True)
                return True
            except Exception:
                return False
        finally:
            pass

    async def recover_crashed_sessions(self, llm_router: Any = None) -> int:
        recovered = 0
        for path in self.tmp_dir.glob("sess_*.jsonl"):
            if path == self._active_session_file:
                continue
            try:
                ok = await self.distill_and_delete_session(llm_router, path)
                if ok:
                    recovered += 1
            except Exception:
                continue
        return recovered

    @staticmethod
    def _memory_row(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "doc_id": row["doc_id"],
            "id": row["doc_id"],
            "collection": row["collection"],
            "document": row["document"],
            "metadata": json.loads(row["metadata_json"] or "{}"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }


_memory_store: Optional[MemoryStore] = None


def get_memory_store() -> MemoryStore:
    global _memory_store
    if _memory_store is None:
        _memory_store = MemoryStore()
    return _memory_store

