from __future__ import annotations

from fastapi import APIRouter, HTTPException

from engine.memory_store import MemoryStore
from engine.personality import PersonalityEngine
from models.memory import Memory, MemoryQuery
from models.npc import NPCCreate, NPCState, NPCUpdate

router = APIRouter(prefix="/api/npcs", tags=["npcs"])

personality_engine: PersonalityEngine
memory_store: MemoryStore


def init(pe: PersonalityEngine, ms: MemoryStore) -> None:
    global personality_engine, memory_store
    personality_engine = pe
    memory_store = ms


@router.post("", response_model=NPCState)
async def create_npc(data: NPCCreate) -> NPCState:
    return personality_engine.create_npc(data)


@router.get("", response_model=list[NPCState])
async def list_npcs() -> list[NPCState]:
    return personality_engine.get_all_npcs()


@router.get("/{npc_id}", response_model=NPCState)
async def get_npc(npc_id: str) -> NPCState:
    npc = personality_engine.get_npc(npc_id)
    if npc is None:
        raise HTTPException(status_code=404, detail="NPC not found")
    return npc


@router.patch("/{npc_id}", response_model=NPCState)
async def update_npc(npc_id: str, data: NPCUpdate) -> NPCState:
    npc = personality_engine.update_npc(npc_id, data)
    if npc is None:
        raise HTTPException(status_code=404, detail="NPC not found")
    return npc


@router.delete("/{npc_id}")
async def delete_npc(npc_id: str) -> dict[str, str]:
    if not personality_engine.delete_npc(npc_id):
        raise HTTPException(status_code=404, detail="NPC not found")
    memory_store.clear_npc_memories(npc_id)
    return {"status": "deleted"}


@router.get("/{npc_id}/memories", response_model=list[Memory])
async def get_memories(npc_id: str, limit: int = 10) -> list[Memory]:
    npc = personality_engine.get_npc(npc_id)
    if npc is None:
        raise HTTPException(status_code=404, detail="NPC not found")
    return memory_store.get_recent_memories(npc_id, limit=limit)


@router.post("/{npc_id}/memories/search", response_model=list[Memory])
async def search_memories(npc_id: str, query: MemoryQuery) -> list[Memory]:
    npc = personality_engine.get_npc(npc_id)
    if npc is None:
        raise HTTPException(status_code=404, detail="NPC not found")
    query.npc_id = npc_id
    return memory_store.query_memories(query)


@router.get("/{npc_id}/memories/count")
async def memory_count(npc_id: str) -> dict[str, int]:
    return {"count": memory_store.get_memory_count(npc_id)}
