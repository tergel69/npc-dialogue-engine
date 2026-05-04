from __future__ import annotations

import hashlib
import logging
import random
import re
from typing import Optional

from engine.memory_store import MemoryStore
from engine.personality import PersonalityEngine
from models.dialogue import DialogueResponse
from models.memory import Memory, MemoryImportance, MemoryQuery, MemoryType
from models.npc import Mood, NPCState

logger = logging.getLogger(__name__)


# ── Response templates keyed by (mood, relationship_tier) ───────────
# Tiers: hostile (<-0.3), cold (-0.3..0), neutral (0..0.3), warm (0.3..0.7), close (>0.7)

_GREETINGS: dict[str, list[str]] = {
    "hostile": [
        "What do you want, {player}?",
        "*narrows eyes* You again.",
        "I don't have time for you, {player}.",
        "You've got some nerve showing up here.",
    ],
    "cold": [
        "Oh... it's you, {player}.",
        "*barely glances up* {player}.",
        "What brings you here?",
        "State your business.",
    ],
    "neutral": [
        "Hello there, {player}.",
        "Ah, {player}. What can I do for you?",
        "Good to see you, {player}.",
        "*nods* {player}.",
    ],
    "warm": [
        "Ah, {player}! Good to see you again!",
        "{player}, my friend! Welcome back.",
        "*smiles warmly* {player}! Come, come.",
        "Always a pleasure, {player}!",
    ],
    "close": [
        "{player}! I was just thinking about you!",
        "My dear friend {player}! What a delight!",
        "*beams* {player}! You always brighten my day.",
        "There you are, {player}! I've missed our chats.",
    ],
}

_MOOD_ACTIONS: dict[str, list[str]] = {
    "happy": ["*smiling broadly*", "*with a cheerful laugh*", "*eyes twinkling*"],
    "sad": ["*with a heavy sigh*", "*looking downcast*", "*voice trailing off*"],
    "angry": ["*clenching fists*", "*through gritted teeth*", "*scowling*"],
    "neutral": ["*thoughtfully*", "*nodding slowly*", "*considering carefully*"],
    "excited": ["*bouncing with energy*", "*eyes wide*", "*gesturing eagerly*"],
    "fearful": ["*glancing around nervously*", "*lowering voice*", "*fidgeting*"],
    "suspicious": ["*eyeing you carefully*", "*leaning back*", "*stroking chin*"],
    "friendly": ["*with open arms*", "*warmly*", "*genuinely pleased*"],
}

# Topic-detection patterns and response templates
_TOPIC_RESPONSES: list[tuple[list[str], list[str]]] = [
    (
        ["hello", "hi ", "hey", "greet", "good morning", "good evening", "howdy"],
        [
            "{greeting} {mood_action} What brings you to {location} today?",
            "{greeting} {mood_action} It's been {time_word} since we last spoke.",
            "{greeting} {mood_action} The {location} has been {atmosphere} lately.",
        ],
    ),
    (
        ["how are you", "how's it going", "how do you feel", "what's up", "how have you been"],
        [
            "{mood_action} {mood_feeling}, if I'm being honest. {mood_reason}",
            "Well, {player}, {mood_feeling}. {occupation_comment}",
            "{mood_action} Can't complain too much. {quirk_action}",
        ],
    ),
    (
        ["buy", "sell", "trade", "price", "cost", "shop", "wares", "goods", "purchase"],
        [
            "{mood_action} Interested in {trade_topic}, are you? {trade_comment}",
            "Ah, a customer! {mood_action} Let me show you what I have. {trade_comment}",
            "{trade_comment} {mood_action} I might have just the thing.",
        ],
    ),
    (
        ["quest", "help", "task", "mission", "job", "work", "adventure"],
        [
            "{mood_action} Looking for work, {player}? {quest_hook}",
            "Hmm, there might be something you could help with. {quest_hook}",
            "{mood_action} Funny you should ask. {quest_hook}",
        ],
    ),
    (
        ["rumor", "gossip", "news", "heard", "tell me about", "what do you know"],
        [
            "{mood_action} {gossip_response}",
            "*lowers voice* Well, between you and me... {gossip_response}",
            "You want to know what I've heard? {mood_action} {gossip_response}",
        ],
    ),
    (
        ["fight", "battle", "war", "attack", "danger", "threat", "enemy", "weapon", "sword", "armor"],
        [
            "{mood_action} {combat_response}",
            "You speak of violence? {mood_action} {combat_response}",
            "{combat_response} {mood_action} These are uncertain times.",
        ],
    ),
    (
        ["thank", "thanks", "grateful", "appreciate"],
        [
            "{mood_action} You're welcome, {player}. {kindness_response}",
            "Think nothing of it. {mood_action} {kindness_response}",
            "{mood_action} That's what {relationship_word} are for.",
        ],
    ),
    (
        ["sorry", "apologize", "forgive", "my fault", "mistake"],
        [
            "{mood_action} {forgiveness_response}",
            "*pauses* {forgiveness_response} {mood_action}",
            "{forgiveness_response}",
        ],
    ),
    (
        ["goodbye", "bye", "farewell", "see you", "leaving", "go now"],
        [
            "{mood_action} Safe travels, {player}. {farewell_extra}",
            "Until next time, {player}. {mood_action}",
            "{farewell_extra} {mood_action} Don't be a stranger.",
        ],
    ),
    (
        ["name", "who are you", "tell me about yourself", "introduce", "what do you do"],
        [
            "{mood_action} I'm {npc_name}, {occupation_desc}. {backstory_snippet}",
            "The name's {npc_name}. {occupation_desc}. {mood_action} {backstory_snippet}",
            "{mood_action} {npc_name}, at your service. {occupation_desc}.",
        ],
    ),
]

_FALLBACK_RESPONSES: list[str] = [
    "{greeting} {mood_action} You mentioned something about \"{topic}\"... {pondering}",
    "{mood_action} {pondering} Tell me more about what you mean, {player}.",
    "{greeting} {mood_action} Interesting you'd bring that up. {memory_reference}",
    "{mood_action} Hmm, \"{topic}\"... {pondering} {memory_reference}",
    "{greeting} {mood_action} I'll have to think on that. {quirk_action}",
]


def _relationship_tier(score: float) -> str:
    if score < -0.3:
        return "hostile"
    if score < 0.0:
        return "cold"
    if score < 0.3:
        return "neutral"
    if score < 0.7:
        return "warm"
    return "close"


def _deterministic_choice(choices: list[str], seed: str) -> str:
    idx = int(hashlib.md5(seed.encode()).hexdigest(), 16) % len(choices)
    return choices[idx]


class DialogueEngine:
    """Generates NPC dialogue using personality + memories — no external API needed."""

    def __init__(
        self,
        personality_engine: PersonalityEngine,
        memory_store: MemoryStore,
    ) -> None:
        self._personality = personality_engine
        self._memory = memory_store

    async def generate_dialogue(
        self,
        npc_id: str,
        player_message: str,
        player_name: str = "Player",
        context: Optional[str] = None,
    ) -> DialogueResponse:
        npc = self._personality.get_npc(npc_id)
        if npc is None:
            raise ValueError(f"NPC {npc_id} not found")

        relevant_memories = self._memory.query_memories(
            MemoryQuery(npc_id=npc_id, query=player_message, limit=5)
        )
        player_memories = self._memory.get_memories_about(npc_id, player_name, limit=3)
        gossip_memories = self._memory.query_memories(
            MemoryQuery(
                npc_id=npc_id,
                query=player_message,
                limit=3,
                memory_types=[MemoryType.GOSSIP],
            )
        )

        all_memories = {m.id: m for m in relevant_memories + player_memories + gossip_memories}
        unique_memories = list(all_memories.values())

        message = self._build_response(npc, player_message, player_name, unique_memories)

        mood_change = self._compute_mood_shift(npc, player_message)
        rel_delta = self._compute_relationship_delta(npc, player_message)

        if mood_change:
            self._personality.update_mood(npc_id, mood_change)
        self._personality.update_relationship(npc_id, player_name, rel_delta)

        memory_summary = f"{player_name} asked about: {player_message[:80]}"
        self._memory.store_memory(
            Memory(
                npc_id=npc_id,
                memory_type=MemoryType.INTERACTION,
                content=memory_summary,
                importance=MemoryImportance.MEDIUM,
                emotional_tone=npc.mood.value,
                related_entities=[player_name],
            )
        )

        return DialogueResponse(
            npc_id=npc_id,
            npc_name=npc.name,
            message=message,
            mood_change=mood_change.value if mood_change else None,
            relationship_change=rel_delta,
            memories_formed=[memory_summary],
            inner_thoughts=self._inner_thought(npc, player_name),
        )

    def _build_response(
        self,
        npc: NPCState,
        player_message: str,
        player_name: str,
        memories: list[Memory],
    ) -> str:
        rel_score = npc.relationships.get(player_name, 0.0)
        tier = _relationship_tier(rel_score)
        msg_lower = player_message.lower()
        seed = f"{npc.id}:{player_message}:{random.randint(0, 999)}"

        # Detect topic
        template_pool: list[str] | None = None
        for patterns, templates in _TOPIC_RESPONSES:
            if any(p in msg_lower for p in patterns):
                template_pool = templates
                break

        if template_pool is None:
            template_pool = _FALLBACK_RESPONSES

        template = random.choice(template_pool)
        filled = self._fill_template(template, npc, player_name, player_message, tier, memories, seed)

        # Apply speech style transformations
        filled = self._apply_speech_style(filled, npc)
        return filled

    def _fill_template(
        self,
        template: str,
        npc: NPCState,
        player_name: str,
        player_message: str,
        tier: str,
        memories: list[Memory],
        seed: str,
    ) -> str:
        greetings = _GREETINGS.get(tier, _GREETINGS["neutral"])
        mood_actions = _MOOD_ACTIONS.get(npc.mood.value, _MOOD_ACTIONS["neutral"])

        # Build substitution values
        subs: dict[str, str] = {
            "player": player_name,
            "npc_name": npc.name,
            "greeting": random.choice(greetings).format(player=player_name),
            "mood_action": random.choice(mood_actions),
            "location": npc.location or "this place",
            "topic": player_message[:50],
        }

        # Mood-based feeling
        mood_feelings = {
            "happy": ["I'm doing wonderfully", "Life is good", "Can't complain at all"],
            "sad": ["I've been better, truth be told", "Things have been weighing on me", "It's been a difficult time"],
            "angry": ["Don't get me started", "I'm fed up, honestly", "There's been too much going wrong"],
            "neutral": ["I'm getting by", "Same as always, really", "Can't complain"],
            "excited": ["I'm buzzing with energy today", "Something wonderful might be happening", "I can barely contain myself"],
            "fearful": ["I've been on edge lately", "Something doesn't feel right", "I'm worried, {player}"],
            "suspicious": ["I'm watching, always watching", "Trust is earned, not given", "One must be careful these days"],
            "friendly": ["I'm feeling great, especially now you're here", "All the better for seeing you", "Wonderful, truly wonderful"],
        }
        subs["mood_feeling"] = random.choice(
            mood_feelings.get(npc.mood.value, mood_feelings["neutral"])
        ).format(player=player_name)

        # Mood reason based on personality
        mood_reasons = {
            "happy": "The work has been going well." if npc.personality.conscientiousness > 0.6 else "I've been enjoying life.",
            "sad": "Loss weighs heavy on the soul." if npc.personality.neuroticism > 0.5 else "But I'll manage.",
            "angry": "Some things need to change around here." if npc.personality.agreeableness < 0.4 else "But I try to keep calm.",
            "neutral": "Just keeping busy with my duties." if npc.personality.conscientiousness > 0.6 else "Taking each day as it comes.",
            "excited": "There's so much to discover!" if npc.personality.openness > 0.6 else "Good things are on the horizon.",
            "fearful": "I've heard troubling rumors." if npc.personality.neuroticism > 0.5 else "But I'm sure it will pass.",
            "suspicious": "Can't be too careful." if npc.personality.agreeableness < 0.5 else "Though I try to give benefit of the doubt.",
            "friendly": "Good company makes everything better!" if npc.personality.extraversion > 0.6 else "I appreciate your visit.",
        }
        subs["mood_reason"] = mood_reasons.get(npc.mood.value, "")

        # Occupation comment
        occ = npc.occupation or "resident"
        occupation_comments = [
            f"Being a {occ.lower()} keeps me busy.",
            f"The life of a {occ.lower()} isn't always easy, but it's honest work.",
            f"As a {occ.lower()}, I see all sorts come through here.",
        ]
        subs["occupation_comment"] = random.choice(occupation_comments)
        subs["occupation_desc"] = f"{occ.lower()} here at {npc.location or 'this establishment'}"

        # Quirk action
        if npc.quirks:
            quirk = random.choice(npc.quirks)
            subs["quirk_action"] = f"*{quirk.lower().rstrip('.')}*"
        else:
            subs["quirk_action"] = ""

        # Backstory snippet
        if npc.backstory:
            sentences = [s.strip() for s in npc.backstory.split(".") if s.strip()]
            subs["backstory_snippet"] = (sentences[0] + ".") if sentences else ""
        else:
            subs["backstory_snippet"] = ""

        # Time words
        subs["time_word"] = random.choice(["a while", "some time", "ages", "too long"])
        subs["atmosphere"] = random.choice(["quiet", "bustling", "tense", "peaceful", "lively"])

        # Trade-related
        trade_topics = {
            "innkeeper": "drinks and a warm meal",
            "blacksmith": "fine weapons and armor",
            "herbalist": "potions and remedies",
            "merchant": "exotic goods and curiosities",
            "guard": "protection services",
        }
        occ_lower = (npc.occupation or "").lower()
        trade_default = "my services"
        for key, val in trade_topics.items():
            if key in occ_lower:
                trade_default = val
                break
        subs["trade_topic"] = trade_default

        trade_comments = [
            f"I pride myself on quality. Everything here at {npc.location or 'my shop'} is the best you'll find.",
            "My prices are fair, and my goods are genuine. Mostly.",
            "You won't find better quality anywhere in the region.",
        ]
        subs["trade_comment"] = random.choice(trade_comments)

        # Quest hooks based on personality
        quest_hooks = []
        if npc.personality.conscientiousness > 0.7:
            quest_hooks.append("There's a matter that requires someone... reliable.")
        if npc.personality.openness > 0.7:
            quest_hooks.append("I've heard tales of something strange beyond the hills.")
        if npc.personality.neuroticism > 0.6:
            quest_hooks.append("Something has been troubling me, and I could use help.")
        if npc.personality.agreeableness > 0.7:
            quest_hooks.append("A friend of mine needs help, and I promised I'd find someone.")
        if not quest_hooks:
            quest_hooks.append("There might be something, but I'd need to trust you more first.")
        subs["quest_hook"] = random.choice(quest_hooks)

        # Gossip response based on memories
        gossip_parts: list[str] = []
        for m in memories:
            if m.memory_type == MemoryType.GOSSIP:
                gossip_parts.append(m.content[:80])
        if npc.opinions:
            for entity, opinion in list(npc.opinions.items())[:2]:
                gossip_parts.append(f"I've formed my own thoughts about {entity}: {opinion[:60]}")
        if gossip_parts:
            subs["gossip_response"] = random.choice(gossip_parts)
        else:
            subs["gossip_response"] = random.choice([
                "I haven't heard much lately, but I keep my ears open.",
                "The town's been quiet. Too quiet, some might say.",
                "Nothing worth repeating. Yet.",
            ])

        # Combat response based on backstory/personality
        if npc.personality.agreeableness < 0.4:
            subs["combat_response"] = random.choice([
                "A fight, you say? I'm no stranger to bloodshed.",
                "Steel solves many problems. What needs solving?",
                "Name your enemy and I'll tell you their weakness.",
            ])
        elif npc.personality.neuroticism > 0.6:
            subs["combat_response"] = random.choice([
                "Fighting? Oh, I'd rather not think about it.",
                "Please be careful out there. The world is dangerous enough.",
                "Violence is never the answer... well, rarely.",
            ])
        else:
            subs["combat_response"] = random.choice([
                "I hope it doesn't come to that, but one must be prepared.",
                "These are troubled times. Best to stay vigilant.",
                "If there's a threat, we should deal with it together.",
            ])

        # Kindness responses
        if npc.personality.agreeableness > 0.6:
            subs["kindness_response"] = "It warms my heart to help."
        else:
            subs["kindness_response"] = "Just don't expect it to become a habit."

        # Forgiveness
        rel = npc.relationships.get(player_name, 0.0)
        if rel > 0.3:
            subs["forgiveness_response"] = f"Of course, {player_name}. We all make mistakes. Water under the bridge."
        elif rel < -0.2:
            subs["forgiveness_response"] = "Words are easy. Actions speak louder."
        else:
            subs["forgiveness_response"] = "I appreciate you saying that. Let's move forward."

        subs["relationship_word"] = "friends" if rel > 0.3 else "neighbors" if rel > 0 else "acquaintances"

        # Farewell extras
        subs["farewell_extra"] = random.choice([
            f"May the road treat you well.",
            f"Come back to {npc.location or 'visit'} anytime.",
            f"Watch yourself out there.",
            f"Until our paths cross again.",
        ])

        # Pondering
        pondering_options = [
            "Let me think on that...",
            "That's an interesting thought.",
            "I haven't considered that before.",
            "Hmm, there's more to this than meets the eye.",
        ]
        if npc.personality.openness > 0.7:
            pondering_options.append("How fascinating! Tell me more.")
        if npc.personality.conscientiousness > 0.7:
            pondering_options.append("I'd need to look into that properly.")
        subs["pondering"] = random.choice(pondering_options)

        # Memory reference
        if memories:
            recent = random.choice(memories)
            subs["memory_reference"] = f"Now that I think of it, I recall {recent.content[:60]}..."
        else:
            subs["memory_reference"] = ""

        # Fill template
        result = template
        for key, value in subs.items():
            result = result.replace("{" + key + "}", value)
        return result.strip()

    def _apply_speech_style(self, text: str, npc: NPCState) -> str:
        """Apply NPC's speech style quirks to the response."""
        style = (npc.speech_style or "").lower()

        if "formal" in style or "authoritative" in style:
            text = text.replace("Yeah", "Indeed").replace("yeah", "indeed")
            text = text.replace("gonna", "going to").replace("wanna", "want to")
        if "gruff" in style or "terse" in style:
            # Shorten sentences somewhat
            sentences = text.split(". ")
            if len(sentences) > 3:
                text = ". ".join(sentences[:3]) + "."
        if "motherly" in style or "warm" in style:
            if not text.endswith("dear.") and random.random() < 0.3:
                text = text.rstrip(".!") + ", dear."
        if "mysterious" in style or "riddle" in style:
            if random.random() < 0.25:
                riddle_adds = [
                    " But perhaps the question is more important than the answer...",
                    " Some things are best left to the stars to decide.",
                    " The veil between knowing and unknowing is thin.",
                ]
                text += random.choice(riddle_adds)
        if "fast" in style or "enthusiastic" in style:
            if random.random() < 0.3:
                text = text.rstrip(".") + "! " + random.choice([
                    "Trust me on this one!",
                    "I know a guy who knows a guy.",
                    "Best deal you'll find anywhere!",
                ])

        return text

    def _compute_mood_shift(self, npc: NPCState, message: str) -> Optional[Mood]:
        """Determine if the player's message shifts the NPC's mood."""
        msg = message.lower()
        positive_words = {"thank", "love", "beautiful", "great", "wonderful", "help", "friend", "amazing", "kind", "gift"}
        negative_words = {"hate", "ugly", "stupid", "kill", "fight", "threat", "attack", "steal", "liar", "die"}
        fear_words = {"danger", "monster", "curse", "doom", "dark", "haunted", "demon", "death"}

        pos_count = sum(1 for w in positive_words if w in msg)
        neg_count = sum(1 for w in negative_words if w in msg)
        fear_count = sum(1 for w in fear_words if w in msg)

        # Higher neuroticism → more reactive to negative stimuli
        reactivity = npc.personality.neuroticism

        if pos_count > neg_count and pos_count > 0:
            if npc.personality.extraversion > 0.6:
                return Mood.EXCITED
            return Mood.HAPPY
        if neg_count > pos_count and neg_count > 0:
            if reactivity > 0.6:
                return Mood.ANGRY
            if npc.personality.agreeableness > 0.6:
                return Mood.SAD
            return Mood.SUSPICIOUS
        if fear_count > 0 and reactivity > 0.5:
            return Mood.FEARFUL

        return None

    def _compute_relationship_delta(self, npc: NPCState, message: str) -> float:
        """Compute how the message affects the relationship score."""
        msg = message.lower()
        positive = {"thank", "please", "help", "friend", "love", "gift", "kind", "trust", "respect"}
        negative = {"hate", "stupid", "threat", "kill", "steal", "ugly", "liar", "cheat", "betray"}

        pos = sum(1 for w in positive if w in msg)
        neg = sum(1 for w in negative if w in msg)

        # Agreeableness affects how much positive interactions boost relationship
        agree_bonus = 0.02 if npc.personality.agreeableness > 0.6 else 0.0

        delta = (pos * (0.05 + agree_bonus)) - (neg * 0.08)
        return max(-0.2, min(0.2, delta))

    def _inner_thought(self, npc: NPCState, player_name: str) -> str:
        """Generate NPC inner thoughts (visible in details panel)."""
        rel = npc.relationships.get(player_name, 0.0)
        thoughts = []
        if rel > 0.5:
            thoughts.append(f"I quite like {player_name}. A trustworthy soul.")
        elif rel < -0.3:
            thoughts.append(f"I don't trust {player_name}. Something is off about them.")
        else:
            thoughts.append(f"I'm still forming my opinion of {player_name}.")

        if npc.personality.neuroticism > 0.7:
            thoughts.append("I worry too much, I know.")
        if npc.personality.openness > 0.8:
            thoughts.append("Every conversation opens new possibilities.")

        return " ".join(thoughts)
