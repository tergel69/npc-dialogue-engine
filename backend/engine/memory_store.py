from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

import chromadb

from config import CHROMA_PERSIST_DIR, MAX_MEMORY_RESULTS
from models.memory import (
    IMPORTANCE_WEIGHTS,
    Memory,
    MemoryQuery,
    MemoryType,
)


class MemoryStore:
    """Vector-based memory storage using ChromaDB."""

    def __init__(self, persist_dir: str = CHROMA_PERSIST_DIR) -> None:
        self._client = chromadb.Client(
            chromadb.Settings(
                anonymized_telemetry=False,
                is_persistent=True,
                persist_directory=persist_dir,
            )
        )

    def _get_collection(self, npc_id: str) -> chromadb.Collection:
        return self._client.get_or_create_collection(
            name=f"npc_{npc_id}",
            metadata={"hnsw:space": "cosine"},
        )

    def store_memory(self, memory: Memory) -> Memory:
        collection = self._get_collection(memory.npc_id)
        memory_id = memory.id or str(uuid.uuid4())
        timestamp = memory.timestamp or datetime.now(timezone.utc).isoformat()

        metadata: dict[str, str | float] = {
            "memory_type": memory.memory_type.value,
            "importance": memory.importance.value,
            "importance_weight": IMPORTANCE_WEIGHTS[memory.importance],
            "emotional_tone": memory.emotional_tone,
            "related_entities": ",".join(memory.related_entities),
            "timestamp": timestamp,
        }
        if memory.source_npc:
            metadata["source_npc"] = memory.source_npc

        collection.add(
            ids=[memory_id],
            documents=[memory.content],
            metadatas=[metadata],
        )

        memory.id = memory_id
        memory.timestamp = timestamp
        return memory

    def query_memories(
        self,
        query: MemoryQuery,
        limit: Optional[int] = None,
    ) -> list[Memory]:
        collection = self._get_collection(query.npc_id)
        n_results = min(limit or query.limit, MAX_MEMORY_RESULTS)

        where_filter = None
        if query.memory_types:
            type_values = [t.value for t in query.memory_types]
            if len(type_values) == 1:
                where_filter = {"memory_type": type_values[0]}
            else:
                where_filter = {"memory_type": {"$in": type_values}}

        try:
            results = collection.query(
                query_texts=[query.query],
                n_results=n_results,
                where=where_filter,
            )
        except Exception:
            return []

        memories: list[Memory] = []
        if not results["ids"] or not results["ids"][0]:
            return memories

        for i, doc_id in enumerate(results["ids"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            doc = results["documents"][0][i] if results["documents"] else ""
            related = str(meta.get("related_entities", ""))
            memories.append(
                Memory(
                    id=doc_id,
                    npc_id=query.npc_id,
                    memory_type=MemoryType(meta.get("memory_type", "interaction")),
                    content=str(doc),
                    importance=meta.get("importance", "medium"),
                    emotional_tone=str(meta.get("emotional_tone", "neutral")),
                    related_entities=related.split(",") if related else [],
                    timestamp=str(meta.get("timestamp", "")),
                    source_npc=meta.get("source_npc"),
                )
            )
        return memories

    def get_recent_memories(
        self, npc_id: str, limit: int = 10
    ) -> list[Memory]:
        return self.query_memories(
            MemoryQuery(npc_id=npc_id, query="recent events and interactions", limit=limit)
        )

    def get_memories_about(self, npc_id: str, entity: str, limit: int = 5) -> list[Memory]:
        return self.query_memories(
            MemoryQuery(npc_id=npc_id, query=f"interactions with {entity}", limit=limit)
        )

    def clear_npc_memories(self, npc_id: str) -> None:
        try:
            self._client.delete_collection(f"npc_{npc_id}")
        except Exception:
            pass

    def get_memory_count(self, npc_id: str) -> int:
        try:
            collection = self._get_collection(npc_id)
            return collection.count()
        except Exception:
            return 0
