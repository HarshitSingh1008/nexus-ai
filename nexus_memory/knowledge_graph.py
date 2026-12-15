"""
NEXUS AI v4.0 — SQLite Entity-Relation Knowledge Graph Memory
Merged from OpenUltron (`tools/storage/knowledge_graph.py`).

Provides entity and weighted relation storage with pattern queries and neighbor
traversal so NEXUS can connect people, projects, files, and tools across sessions.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from nexus_config.settings import APP_ROOT


@dataclass(slots=True)
class Entity:
    """A node in the knowledge graph."""

    entity_id: str
    entity_type: str  # "person", "project", "tool", "app", "concept", etc.
    name: str
    properties: Dict[str, Any] = field(default_factory=dict)
    created_at: float = 0.0


@dataclass(slots=True)
class Relation:
    """A directed weighted edge between two entities."""

    source_id: str
    target_id: str
    relation_type: str  # "used", "works_on", "depends_on", "related_to", etc.
    weight: float = 1.0
    properties: Dict[str, Any] = field(default_factory=dict)
    created_at: float = 0.0


@dataclass(slots=True)
class GraphQueryResult:
    """Result from a graph pattern query."""

    entities: List[Entity] = field(default_factory=list)
    relations: List[Relation] = field(default_factory=list)


class KnowledgeGraphMemory:
    """SQLite-backed knowledge graph store."""

    def __init__(self, db_path: Union[str, Path, None] = None) -> None:
        self._db_path = Path(db_path) if db_path else (APP_ROOT / "db" / "knowledge_graph.db")
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        with self._lock:
            self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA busy_timeout=5000")
        self._create_tables()

    def _create_tables(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS entities (
                    entity_id   TEXT PRIMARY KEY,
                    entity_type TEXT NOT NULL,
                    name        TEXT NOT NULL,
                    properties  TEXT DEFAULT '{}',
                    created_at  REAL
                );
                CREATE TABLE IF NOT EXISTS relations (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id     TEXT NOT NULL,
                    target_id     TEXT NOT NULL,
                    relation_type TEXT NOT NULL,
                    weight        REAL DEFAULT 1.0,
                    properties    TEXT DEFAULT '{}',
                    created_at    REAL,
                    FOREIGN KEY (source_id) REFERENCES entities(entity_id),
                    FOREIGN KEY (target_id) REFERENCES entities(entity_id)
                );
                CREATE INDEX IF NOT EXISTS idx_relations_source ON relations(source_id);
                CREATE INDEX IF NOT EXISTS idx_relations_target ON relations(target_id);
                CREATE INDEX IF NOT EXISTS idx_relations_type ON relations(relation_type);
                CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(entity_type);
                """
            )
            self._conn.commit()

    def store(self, key: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        meta = metadata or {}
        self.add_entity(
            Entity(
                entity_id=key,
                entity_type=str(meta.get("entity_type", "document")),
                name=str(meta.get("name", key)),
                properties={"content": content, **(meta.get("properties", {}))},
            )
        )

    def retrieve(self, key: str) -> Optional[str]:
        ent = self.get_entity(key)
        if not ent:
            return None
        return ent.properties.get("content", json.dumps(ent.properties))

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        lim = max(1, min(int(top_k or 5), 50))
        with self._lock:
            rows = self._conn.execute(
                "SELECT entity_id, entity_type, name, properties, created_at "
                "FROM entities WHERE name LIKE ? OR entity_type LIKE ? OR properties LIKE ? LIMIT ?",
                (f"%{query}%", f"%{query}%", f"%{query}%", lim),
            ).fetchall()
        results: List[Dict[str, Any]] = []
        for eid, etype, name, props_json, ts in rows:
            props = json.loads(props_json) if props_json else {}
            results.append(
                {
                    "key": eid,
                    "content": props.get("content", ""),
                    "score": 1.0,
                    "metadata": {"entity_type": etype, "name": name, "created_at": ts},
                }
            )
        return results

    def delete(self, key: str) -> bool:
        with self._lock:
            self._conn.execute(
                "DELETE FROM relations WHERE source_id = ? OR target_id = ?", (key, key)
            )
            cur = self._conn.execute("DELETE FROM entities WHERE entity_id = ?", (key,))
            self._conn.commit()
            return cur.rowcount > 0

    def clear(self) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM relations")
            self._conn.execute("DELETE FROM entities")
            self._conn.commit()

    def add_entity(self, entity: Entity) -> None:
        ts = entity.created_at or time.time()
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO entities (entity_id, entity_type, name, properties, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    entity.entity_id,
                    entity.entity_type,
                    entity.name,
                    json.dumps(entity.properties),
                    ts,
                ),
            )
            self._conn.commit()

    def get_entity(self, entity_id: str) -> Optional[Entity]:
        with self._lock:
            row = self._conn.execute(
                "SELECT entity_id, entity_type, name, properties, created_at "
                "FROM entities WHERE entity_id = ?",
                (entity_id,),
            ).fetchone()
        if not row:
            return None
        return Entity(
            entity_id=row[0],
            entity_type=row[1],
            name=row[2],
            properties=json.loads(row[3]) if row[3] else {},
            created_at=row[4] or 0.0,
        )

    def add_relation(self, relation: Relation) -> None:
        ts = relation.created_at or time.time()
        with self._lock:
            # Ensure endpoints exist so graph walks stay referentially sound
            for node_id in (relation.source_id, relation.target_id):
                self._conn.execute(
                    "INSERT OR IGNORE INTO entities (entity_id, entity_type, name, properties, created_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (node_id, "concept", node_id, "{}", ts),
                )
            self._conn.execute(
                "INSERT INTO relations (source_id, target_id, relation_type, weight, properties, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    relation.source_id,
                    relation.target_id,
                    relation.relation_type,
                    relation.weight,
                    json.dumps(relation.properties),
                    ts,
                ),
            )
            self._conn.commit()

    def neighbors(
        self,
        entity_id: str,
        *,
        relation_type: Optional[str] = None,
        direction: str = "both",
        limit: int = 50,
    ) -> List[Entity]:
        lim = max(1, min(int(limit or 50), 200))
        peer_ids: List[str] = []
        with self._lock:
            if direction in ("out", "both"):
                sql = "SELECT target_id FROM relations WHERE source_id = ?"
                params: list = [entity_id]
                if relation_type:
                    sql += " AND relation_type = ?"
                    params.append(relation_type)
                sql += " LIMIT ?"
                params.append(lim)
                peer_ids.extend(r[0] for r in self._conn.execute(sql, params).fetchall())

            if direction in ("in", "both"):
                sql = "SELECT source_id FROM relations WHERE target_id = ?"
                params = [entity_id]
                if relation_type:
                    sql += " AND relation_type = ?"
                    params.append(relation_type)
                sql += " LIMIT ?"
                params.append(lim)
                peer_ids.extend(
                    r[0] for r in self._conn.execute(sql, params).fetchall() if r[0] != entity_id
                )

        seen = set()
        out: List[Entity] = []
        for pid in peer_ids:
            if pid in seen:
                continue
            seen.add(pid)
            ent = self.get_entity(pid)
            if ent:
                out.append(ent)
            if len(out) >= lim:
                break
        return out

    def query_pattern(
        self,
        *,
        entity_type: Optional[str] = None,
        relation_type: Optional[str] = None,
        limit: int = 50,
    ) -> GraphQueryResult:
        lim = max(1, min(int(limit or 50), 200))
        entities: List[Entity] = []
        relations: List[Relation] = []
        with self._lock:
            if entity_type:
                rows = self._conn.execute(
                    "SELECT entity_id, entity_type, name, properties, created_at "
                    "FROM entities WHERE entity_type = ? LIMIT ?",
                    (entity_type, lim),
                ).fetchall()
                for row in rows:
                    entities.append(
                        Entity(
                            entity_id=row[0],
                            entity_type=row[1],
                            name=row[2],
                            properties=json.loads(row[3]) if row[3] else {},
                            created_at=row[4] or 0.0,
                        )
                    )
            if relation_type:
                rows = self._conn.execute(
                    "SELECT source_id, target_id, relation_type, weight, properties, created_at "
                    "FROM relations WHERE relation_type = ? LIMIT ?",
                    (relation_type, lim),
                ).fetchall()
                for row in rows:
                    relations.append(
                        Relation(
                            source_id=row[0],
                            target_id=row[1],
                            relation_type=row[2],
                            weight=row[3],
                            properties=json.loads(row[4]) if row[4] else {},
                            created_at=row[5] or 0.0,
                        )
                    )
        return GraphQueryResult(entities=entities, relations=relations)

    def entity_count(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) FROM entities").fetchone()
            return row[0] if row else 0

    def relation_count(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) FROM relations").fetchone()
            return row[0] if row else 0

    def snapshot(self, limit: int = 30) -> Dict[str, Any]:
        """Return compact JSON-serializable entities and relations for the UI explorer."""
        lim = max(1, min(int(limit), 200))
        with self._lock:
            e_rows = self._conn.execute(
                "SELECT entity_id, entity_type, name, properties, created_at "
                "FROM entities ORDER BY created_at DESC LIMIT ?",
                (lim,),
            ).fetchall()
            r_rows = self._conn.execute(
                "SELECT source_id, target_id, relation_type, weight, properties, created_at "
                "FROM relations ORDER BY id DESC LIMIT ?",
                (lim,),
            ).fetchall()
        entities = [
            {
                "id": row[0],
                "type": row[1],
                "name": row[2],
                "properties": json.loads(row[3]) if row[3] else {},
                "created_at": row[4] or 0.0,
            }
            for row in e_rows
        ]
        relations = [
            {
                "source": row[0],
                "target": row[1],
                "type": row[2],
                "weight": row[3],
                "properties": json.loads(row[4]) if row[4] else {},
                "created_at": row[5] or 0.0,
            }
            for row in r_rows
        ]
        return {"entities": entities, "relations": relations}

    def close(self) -> None:
        with self._lock:
            self._conn.close()


@lru_cache(maxsize=1)
def get_knowledge_graph() -> KnowledgeGraphMemory:
    return KnowledgeGraphMemory()
