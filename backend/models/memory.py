from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class MemoryType(str, Enum):
    INTERACTION = "interaction"
    OBSERVATION = "observation"
    GOSSIP = "gossip"
    OPINION = "opinion"
    EVENT = "event"


class MemoryImportance(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


IMPORTANCE_WEIGHTS: dict[MemoryImportance, float] = {
    MemoryImportance.LOW: 0.25,
    MemoryImportance.MEDIUM: 0.5,
    MemoryImportance.HIGH: 0.75,
    MemoryImportance.CRITICAL: 1.0,
}


class Memory(BaseModel):
    id: str = ""
    npc_id: str
    memory_type: MemoryType
    content: str
    importance: MemoryImportance = MemoryImportance.MEDIUM
    emotional_tone: str = "neutral"
    related_entities: list[str] = Field(default_factory=list)
    timestamp: str = ""
    source_npc: Optional[str] = None


class MemoryQuery(BaseModel):
    npc_id: str
    query: str
    limit: int = 5
    memory_types: Optional[list[MemoryType]] = None
