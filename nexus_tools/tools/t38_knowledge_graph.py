"""
NEXUS AI v4.0 — Tool 38: Knowledge Graph, Fact Memory & User Profile (USER.md)
Merged from OpenUltron (`tools/storage/knowledge_graph.py`, `tools/user_profile_manage.py`,
`server/assistant_tools.py` memory facts).
"""

import json
from typing import Any, Dict, Optional


def knowledge_memory(
    action: str,
    entity_id: str = "",
    entity_type: str = "concept",
    name: str = "",
    source_id: str = "",
    target_id: str = "",
    relation_type: str = "related_to",
    query: str = "",
    fact: str = "",
    entry: str = "",
    new_entry: str = "",
    properties: Optional[Dict[str, Any]] = None,
    limit: int = 20,
    collection: str = "agent_memory",
    clipboard_text: str = "",
) -> str:
    """
    Store and query entity-relation Knowledge Graph, quick facts, and USER.md profile.

    Args:
        action: Knowledge Graph: "add_entity", "add_relation", "neighbors", "query", "search", "delete"
                Quick Facts: "remember", "recall", "forget"
                User Profile (USER.md): "profile_read", "profile_add", "profile_update", "profile_remove"
                Vector memory/clipboard: "vector_recall", "session_recall", "permanent_recall",
                        "task_recall", "clipboard_read", "clipboard_write"
    """
    try:
        act = (action or "").strip().lower()
        if act in ("vector_recall", "session_recall", "permanent_recall", "task_recall", "clipboard_read", "clipboard_write"):
            from nexus_tools.registry import get_tool_registry

            if act == "vector_recall":
                return get_tool_registry().execute_sync(
                    "local_vector_db",
                    {
                        "action": "search",
                        "collection": collection,
                        "query": query or fact or entry,
                        "n_results": min(max(int(limit), 1), 20),
                    },
                )
            if act in ("session_recall", "permanent_recall", "task_recall"):
                from nexus_memory.memory_store import get_memory_store
                store = get_memory_store()
                if act == "session_recall":
                    result = store.search_current_session(query or fact or entry, limit=limit)
                elif act == "permanent_recall":
                    result = store.recall_permanent(query or fact or entry, limit=limit)
                else:
                    hours = float(properties.get("hours_back", 24 * 365)) if properties else 24 * 365
                    result = store.recall_tasks(query or fact or entry, hours, limit)
                return json.dumps({"success": True, "result": result, "error": None})
            if act == "clipboard_read":
                return get_tool_registry().execute_sync(
                    "clipboard_manager", {"action": "read"}
                )
            return get_tool_registry().execute_sync(
                "clipboard_manager",
                {"action": "write", "text": clipboard_text or entry or fact},
            )

        from nexus_memory.knowledge_graph import Entity, Relation, get_knowledge_graph
        from nexus_memory.user_profile import get_user_profile

        kg = get_knowledge_graph()
        prof = get_user_profile()

        if act == "add_entity":
            eid = (entity_id or name).strip()
            if not eid:
                return json.dumps({"success": False, "result": None, "error": "entity_id or name required"})
            kg.add_entity(Entity(entity_id=eid, entity_type=entity_type, name=name or eid, properties=properties or {}))
            return json.dumps({"success": True, "result": {"entity_id": eid, "entity_type": entity_type}, "error": None})

        if act == "add_relation":
            if not source_id or not target_id:
                return json.dumps({"success": False, "result": None, "error": "source_id and target_id required"})
            kg.add_relation(
                Relation(source_id=source_id, target_id=target_id, relation_type=relation_type, properties=properties or {})
            )
            return json.dumps({
                "success": True,
                "result": f"{source_id} -[{relation_type}]-> {target_id}",
                "error": None,
            })

        if act == "neighbors":
            eid = (entity_id or name).strip()
            if not eid:
                return json.dumps({"success": False, "result": None, "error": "entity_id required"})
            ents = kg.neighbors(eid, relation_type=relation_type if relation_type != "related_to" else None, limit=limit)
            return json.dumps({
                "success": True,
                "result": [{"entity_id": e.entity_id, "type": e.entity_type, "name": e.name, "properties": e.properties} for e in ents],
                "error": None,
            })

        if act == "query":
            res = kg.query_pattern(
                entity_type=entity_type if entity_type and entity_type != "concept" else None,
                relation_type=relation_type if relation_type and relation_type != "related_to" else None,
                limit=limit,
            )
            return json.dumps({
                "success": True,
                "result": {
                    "entities": [{"id": e.entity_id, "type": e.entity_type, "name": e.name} for e in res.entities],
                    "relations": [{"source": r.source_id, "target": r.target_id, "type": r.relation_type} for r in res.relations],
                },
                "error": None,
            })

        if act == "search":
            hits = kg.search(query or name or fact, top_k=limit)
            return json.dumps({"success": True, "result": hits, "error": None})

        if act == "delete":
            ok = kg.delete(entity_id or name)
            return json.dumps({"success": ok, "result": "Deleted" if ok else None, "error": None if ok else "Entity not found"})

        if act == "remember":
            res = prof.remember(fact or entry)
            return json.dumps({"success": bool(res.get("ok")), "result": res if res.get("ok") else None, "error": res.get("error")})

        if act == "recall":
            return json.dumps({"success": True, "result": prof.recall(limit=limit), "error": None})

        if act == "forget":
            n = prof.forget(fact or query or entry)
            return json.dumps({"success": True, "result": f"Forgot {n} fact(s)", "error": None})

        if act == "profile_read":
            return json.dumps({"success": True, "result": prof.read_profile() or "(empty)", "error": None})

        if act == "profile_add":
            res = prof.add_profile_entry(entry or fact)
            return json.dumps({"success": bool(res.get("ok")), "result": res if res.get("ok") else None, "error": res.get("error")})

        if act == "profile_update":
            res = prof.update_profile_entry(entry, new_entry)
            return json.dumps({"success": bool(res.get("ok")), "result": res if res.get("ok") else None, "error": res.get("error")})

        if act == "profile_remove":
            res = prof.remove_profile_entry(entry or fact)
            return json.dumps({"success": bool(res.get("ok")), "result": res if res.get("ok") else None, "error": res.get("error")})

        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
