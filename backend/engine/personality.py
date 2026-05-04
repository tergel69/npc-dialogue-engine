from __future__ import annotations

import uuid
from typing import Optional

from models.npc import Mood, NPCCreate, NPCState, NPCUpdate


class PersonalityEngine:
    """Manages NPC personalities, moods, and relationships."""

    def __init__(self) -> None:
        self._npcs: dict[str, NPCState] = {}

    def create_npc(self, data: NPCCreate) -> NPCState:
        npc_id = str(uuid.uuid4())[:8]
        npc = NPCState(
            id=npc_id,
            name=data.name,
            backstory=data.backstory,
            personality=data.personality,
            occupation=data.occupation,
            quirks=data.quirks,
            speech_style=data.speech_style,
            location=data.location,
        )
        self._npcs[npc_id] = npc
        return npc

    def get_npc(self, npc_id: str) -> Optional[NPCState]:
        return self._npcs.get(npc_id)

    def get_all_npcs(self) -> list[NPCState]:
        return list(self._npcs.values())

    def update_npc(self, npc_id: str, data: NPCUpdate) -> Optional[NPCState]:
        npc = self._npcs.get(npc_id)
        if npc is None:
            return None
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(npc, field, value)
        return npc

    def delete_npc(self, npc_id: str) -> bool:
        return self._npcs.pop(npc_id, None) is not None

    def update_mood(self, npc_id: str, mood: Mood, intensity: float = 0.5) -> None:
        npc = self._npcs.get(npc_id)
        if npc is None:
            return
        npc.mood = mood
        npc.mood_intensity = max(0.0, min(1.0, intensity))

    def update_relationship(
        self, npc_id: str, entity: str, delta: float
    ) -> Optional[float]:
        npc = self._npcs.get(npc_id)
        if npc is None:
            return None
        current = npc.relationships.get(entity, 0.0)
        new_val = max(-1.0, min(1.0, current + delta))
        npc.relationships[entity] = new_val
        return new_val

    def set_opinion(self, npc_id: str, entity: str, opinion: str) -> None:
        npc = self._npcs.get(npc_id)
        if npc is None:
            return
        npc.opinions[entity] = opinion

    def get_personality_prompt(self, npc: NPCState) -> str:
        traits = npc.personality
        trait_descriptions: list[str] = []
        if traits.openness > 0.7:
            trait_descriptions.append("imaginative and curious")
        elif traits.openness < 0.3:
            trait_descriptions.append("practical and conventional")
        if traits.conscientiousness > 0.7:
            trait_descriptions.append("organized and disciplined")
        elif traits.conscientiousness < 0.3:
            trait_descriptions.append("spontaneous and flexible")
        if traits.extraversion > 0.7:
            trait_descriptions.append("outgoing and energetic")
        elif traits.extraversion < 0.3:
            trait_descriptions.append("reserved and quiet")
        if traits.agreeableness > 0.7:
            trait_descriptions.append("compassionate and cooperative")
        elif traits.agreeableness < 0.3:
            trait_descriptions.append("competitive and challenging")
        if traits.neuroticism > 0.7:
            trait_descriptions.append("sensitive and prone to worry")
        elif traits.neuroticism < 0.3:
            trait_descriptions.append("emotionally stable and calm")

        quirks_text = ""
        if npc.quirks:
            quirks_text = f"\nQuirks: {', '.join(npc.quirks)}"

        speech_text = ""
        if npc.speech_style:
            speech_text = f"\nSpeech style: {npc.speech_style}"

        occupation_text = ""
        if npc.occupation:
            occupation_text = f"\nOccupation: {npc.occupation}"

        mood_text = f"\nCurrent mood: {npc.mood.value} (intensity: {npc.mood_intensity:.1f})"

        return (
            f"You are {npc.name}, an NPC character.\n"
            f"Backstory: {npc.backstory}\n"
            f"Personality: {', '.join(trait_descriptions) if trait_descriptions else 'balanced'}"
            f"{occupation_text}{quirks_text}{speech_text}{mood_text}"
        )
