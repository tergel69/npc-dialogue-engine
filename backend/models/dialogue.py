from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class DialogueRequest(BaseModel):
    npc_id: str
    player_message: str
    player_name: str = "Player"
    context: Optional[str] = None


class DialogueResponse(BaseModel):
    npc_id: str
    npc_name: str
    message: str
    mood_change: Optional[str] = None
    relationship_change: float = 0.0
    memories_formed: list[str] = Field(default_factory=list)
    inner_thoughts: str = ""


class GossipEvent(BaseModel):
    source_npc_id: str
    source_npc_name: str
    target_npc_id: str
    target_npc_name: str
    topic: str
    content: str
    opinion_formed: str = ""
