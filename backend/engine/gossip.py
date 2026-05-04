from __future__ import annotations

import logging
import random
from typing import Optional

from engine.memory_store import MemoryStore
from engine.personality import PersonalityEngine
from models.dialogue import GossipEvent
from models.memory import Memory, MemoryImportance, MemoryType

logger = logging.getLogger(__name__)

# ── Gossip templates ────────────────────────────────────────
_GOSSIP_ABOUT_PLAYER: list[str] = [
    "You know, {player} came to see me the other day. {spin}",
    "I had a visit from {player} recently. {spin}",
    "That {player}... {spin}",
    "Between you and me, {player} {spin}",
]

_GOSSIP_SPINS_POSITIVE: list[str] = [
    "Seemed like a decent sort, if you ask me.",
    "Was quite polite, actually. Refreshing, that.",
    "I think they might be trustworthy. Time will tell.",
    "Had some interesting things to say.",
    "Could be useful to have around.",
]

_GOSSIP_SPINS_NEGATIVE: list[str] = [
    "Something about them rubbed me the wrong way.",
    "I'm not sure I trust them entirely.",
    "Asked too many questions, if you know what I mean.",
    "Seemed a bit suspicious, don't you think?",
    "I'd keep my guard up around that one.",
]

_GOSSIP_SPINS_NEUTRAL: list[str] = [
    "Hard to tell what they're after.",
    "I couldn't get a read on them, honestly.",
    "They didn't stay long. Make of that what you will.",
    "Seemed harmless enough, but who knows these days?",
]

_IDLE_GOSSIP_TOPICS: list[tuple[str, str]] = [
    ("the weather", "Have you noticed the weather lately? Feels like something's changing."),
    ("strange noises", "Did you hear those strange sounds last night? Coming from the old ruins, I think."),
    ("prices at market", "The prices at market are ridiculous this season. Someone's hoarding, I tell you."),
    ("travelers on the road", "More travelers on the road than usual. Wonder what's drawing them here."),
    ("the old well", "They say the old well at the crossroads has started glowing at midnight."),
    ("missing supplies", "Some supplies went missing from the storehouse. Nobody's talking about it."),
    ("the harvest", "The harvest looks poor this year. Could be a hard winter ahead."),
    ("a mysterious letter", "Someone left a mysterious letter at the town gate. No name, no seal."),
    ("a wandering bard", "A bard passed through yesterday, singing songs about a fallen kingdom."),
    ("wolves in the forest", "Wolves have been spotted closer to town than usual. Stay cautious."),
]

_OPINION_TEMPLATES: list[str] = [
    "Hmm, interesting... I'll keep that in mind.",
    "Well, that changes how I see things.",
    "I had a feeling something was off.",
    "Good to know. You hear things, you piece them together.",
    "I appreciate you telling me. Knowledge is power.",
    "I'll form my own opinion, but thanks for the heads up.",
]


class GossipEngine:
    """Simulates NPC-to-NPC gossip and information spreading — no external API needed."""

    def __init__(
        self,
        personality_engine: PersonalityEngine,
        memory_store: MemoryStore,
    ) -> None:
        self._personality = personality_engine
        self._memory = memory_store
        self._gossip_log: list[GossipEvent] = []

    async def trigger_gossip(
        self,
        source_npc_id: Optional[str] = None,
        target_npc_id: Optional[str] = None,
    ) -> Optional[GossipEvent]:
        npcs = self._personality.get_all_npcs()
        if len(npcs) < 2:
            return None

        if source_npc_id:
            source = self._personality.get_npc(source_npc_id)
        else:
            source = random.choice(npcs)

        if source is None:
            return None

        candidates = [n for n in npcs if n.id != source.id]
        if not candidates:
            return None

        if target_npc_id:
            target = self._personality.get_npc(target_npc_id)
            if target is None or target.id == source.id:
                target = random.choice(candidates)
        else:
            target = random.choice(candidates)

        source_memories = self._memory.get_recent_memories(source.id, limit=5)

        # Decide what to gossip about
        player_memories = [
            m for m in source_memories if m.memory_type == MemoryType.INTERACTION
        ]

        if player_memories and random.random() < 0.6:
            gossip_event = self._gossip_about_player(source, target, player_memories)
        elif source_memories and random.random() < 0.4:
            gossip_event = self._gossip_about_memory(source, target, source_memories)
        else:
            gossip_event = self._gossip_idle(source, target)

        # Store gossip as memory for the listener
        self._memory.store_memory(
            Memory(
                npc_id=target.id,
                memory_type=MemoryType.GOSSIP,
                content=f"{source.name} told me: {gossip_event.content}",
                importance=MemoryImportance.MEDIUM,
                emotional_tone="curious",
                related_entities=[source.name],
                source_npc=source.id,
            )
        )

        # Listener forms opinion
        if gossip_event.opinion_formed:
            self._personality.set_opinion(
                target.id, gossip_event.topic, gossip_event.opinion_formed
            )

        self._gossip_log.append(gossip_event)
        return gossip_event

    def get_gossip_log(self, limit: int = 20) -> list[GossipEvent]:
        return self._gossip_log[-limit:]

    def _gossip_about_player(self, source, target, memories) -> GossipEvent:
        """Source gossips about a player interaction."""
        memory = random.choice(memories)

        # Extract player name from memory content
        content = memory.content
        entities = memory.related_entities
        player_name = entities[0] if entities else "a visitor"

        # Source's personality affects the spin
        rel_score = source.relationships.get(player_name, 0.0)
        if rel_score > 0.2:
            spins = _GOSSIP_SPINS_POSITIVE
        elif rel_score < -0.2:
            spins = _GOSSIP_SPINS_NEGATIVE
        else:
            spins = _GOSSIP_SPINS_NEUTRAL

        # Higher neuroticism → more dramatic retelling
        if source.personality.neuroticism > 0.7:
            spins = spins + [
                "It made me quite nervous, to be honest.",
                "I couldn't stop thinking about it afterward.",
            ]

        # Higher extraversion → more embellishment
        if source.personality.extraversion > 0.7:
            spins = spins + [
                "You should have seen it! Quite the scene.",
                "Everyone was watching, I tell you!",
            ]

        spin = random.choice(spins)
        template = random.choice(_GOSSIP_ABOUT_PLAYER)
        gossip_text = template.format(player=player_name, spin=spin)

        # Listener forms opinion based on their own personality
        if target.personality.agreeableness > 0.6:
            opinion = random.choice([
                "I'll give them a chance.",
                "Everyone deserves the benefit of the doubt.",
            ])
        elif target.personality.neuroticism > 0.6:
            opinion = random.choice([
                "I'm not sure how I feel about that...",
                "That's concerning. I'll be careful.",
            ])
        else:
            opinion = random.choice(_OPINION_TEMPLATES)

        return GossipEvent(
            source_npc_id=source.id,
            source_npc_name=source.name,
            target_npc_id=target.id,
            target_npc_name=target.name,
            topic=player_name,
            content=gossip_text,
            opinion_formed=opinion,
        )

    def _gossip_about_memory(self, source, target, memories) -> GossipEvent:
        """Source shares a recent memory with the target."""
        memory = random.choice(memories)
        content_snippet = memory.content[:80]

        intros = [
            f"You know, I was thinking about {content_snippet}...",
            f"I keep coming back to this: {content_snippet}.",
            f"Have I told you about {content_snippet}?",
            f"Something's been on my mind: {content_snippet}.",
        ]

        return GossipEvent(
            source_npc_id=source.id,
            source_npc_name=source.name,
            target_npc_id=target.id,
            target_npc_name=target.name,
            topic=content_snippet[:40],
            content=random.choice(intros),
            opinion_formed=random.choice(_OPINION_TEMPLATES),
        )

    def _gossip_idle(self, source, target) -> GossipEvent:
        """Generic small talk between NPCs."""
        topic, content = random.choice(_IDLE_GOSSIP_TOPICS)
        return GossipEvent(
            source_npc_id=source.id,
            source_npc_name=source.name,
            target_npc_id=target.id,
            target_npc_name=target.name,
            topic=topic,
            content=content,
            opinion_formed="",
        )
