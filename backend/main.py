from __future__ import annotations

import asyncio
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import GOSSIP_INTERVAL_SECONDS
from engine.dialogue import DialogueEngine
from engine.gossip import GossipEngine
from engine.memory_store import MemoryStore
from engine.personality import PersonalityEngine
from models.npc import NPCCreate, PersonalityTraits
from routers import dialogue as dialogue_router
from routers import npcs as npcs_router

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

personality_engine = PersonalityEngine()
memory_store = MemoryStore()
dialogue_engine = DialogueEngine(personality_engine, memory_store)
gossip_engine = GossipEngine(personality_engine, memory_store)

_gossip_task: asyncio.Task | None = None


async def _gossip_loop() -> None:
    """Background task: NPCs gossip with each other periodically."""
    while True:
        await asyncio.sleep(GOSSIP_INTERVAL_SECONDS)
        npcs = personality_engine.get_all_npcs()
        if len(npcs) >= 2:
            try:
                event = await gossip_engine.trigger_gossip()
                if event:
                    logger.info(
                        "Gossip: %s told %s about '%s'",
                        event.source_npc_name,
                        event.target_npc_name,
                        event.topic,
                    )
            except Exception:
                logger.exception("Gossip loop error")


def _seed_demo_npcs() -> None:
    """Create some starter NPCs for the demo."""
    demo_npcs = [
        NPCCreate(
            name="Elara the Innkeeper",
            backstory="Elara has run the Silver Stag Inn for 20 years. She knows everyone's secrets and serves the best mead in the region. She lost her husband to the wars and raised her daughter alone.",
            personality=PersonalityTraits(
                openness=0.7,
                conscientiousness=0.8,
                extraversion=0.9,
                agreeableness=0.8,
                neuroticism=0.3,
            ),
            occupation="Innkeeper",
            quirks=["Polishes mugs when nervous", "Calls everyone 'dear'", "Has a pet raven named Shadow"],
            speech_style="Warm and motherly, with occasional sharp wit. Uses folksy expressions.",
            location="The Silver Stag Inn",
        ),
        NPCCreate(
            name="Grim Thornwall",
            backstory="A retired mercenary turned blacksmith. He's seen too much bloodshed and now seeks peace through his craft. He has a mysterious scar across his left eye and refuses to talk about his past missions.",
            personality=PersonalityTraits(
                openness=0.3,
                conscientiousness=0.9,
                extraversion=0.2,
                agreeableness=0.4,
                neuroticism=0.5,
            ),
            occupation="Blacksmith",
            quirks=["Talks to his hammer", "Only smiles when forging", "Collects rare metals"],
            speech_style="Gruff and terse. Uses short sentences. Occasional military jargon.",
            location="Thornwall Forge",
        ),
        NPCCreate(
            name="Lyssa Moonwhisper",
            backstory="A young herbalist and apprentice mage who arrived in town two years ago. She claims to be from a distant academy but is evasive about the details. She has an uncanny knack for knowing things she shouldn't.",
            personality=PersonalityTraits(
                openness=0.95,
                conscientiousness=0.4,
                extraversion=0.6,
                agreeableness=0.7,
                neuroticism=0.6,
            ),
            occupation="Herbalist & Apprentice Mage",
            quirks=["Speaks to plants", "Eyes glow faintly in the dark", "Always carries a mysterious blue vial"],
            speech_style="Dreamy and mysterious. Often speaks in riddles or metaphors. Occasionally switches to formal academic speech.",
            location="Moonwhisper's Apothecary",
        ),
        NPCCreate(
            name="Captain Aldric Voss",
            backstory="The town guard captain who takes his job very seriously. He's from a noble family that fell from grace, and he's determined to rebuild his family's honor through service. He suspects Lyssa is hiding something.",
            personality=PersonalityTraits(
                openness=0.4,
                conscientiousness=0.95,
                extraversion=0.6,
                agreeableness=0.5,
                neuroticism=0.4,
            ),
            occupation="Guard Captain",
            quirks=["Straightens his uniform constantly", "Quotes regulations", "Secret poetry writer"],
            speech_style="Formal and authoritative. Uses military titles. Occasionally lets his guard down with trusted allies.",
            location="Town Guard Barracks",
        ),
        NPCCreate(
            name="Pip Quickfingers",
            backstory="A charming halfling merchant who travels between towns. His deals are always suspiciously good, and he has connections everywhere. He's actually a reformed thief trying to go straight, but old habits die hard.",
            personality=PersonalityTraits(
                openness=0.8,
                conscientiousness=0.3,
                extraversion=0.95,
                agreeableness=0.6,
                neuroticism=0.2,
            ),
            occupation="Traveling Merchant",
            quirks=["Juggles coins when thinking", "Knows a 'guy' for everything", "Tells outrageous stories about his past"],
            speech_style="Fast-talking and enthusiastic. Uses merchant lingo and exaggerations. Drops his voice for 'confidential' deals.",
            location="Market Square",
        ),
    ]

    for npc_data in demo_npcs:
        personality_engine.create_npc(npc_data)
    logger.info("Seeded %d demo NPCs", len(demo_npcs))


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _gossip_task
    _seed_demo_npcs()
    _gossip_task = asyncio.create_task(_gossip_loop())
    logger.info("NPC Dialogue Engine started (free mode — no API keys required)")
    yield
    if _gossip_task:
        _gossip_task.cancel()
        try:
            await _gossip_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Infinite NPC Dialogue Engine",
    description="NPCs with persistent memories, personalities, and gossip networks",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

npcs_router.init(personality_engine, memory_store)
dialogue_router.init(dialogue_engine, gossip_engine)

app.include_router(npcs_router.router)
app.include_router(dialogue_router.router)


@app.get("/api/health")
async def health() -> dict:
    npcs = personality_engine.get_all_npcs()
    return {
        "status": "ok",
        "mode": "free",
        "npc_count": len(npcs),
        "gossip_interval": GOSSIP_INTERVAL_SECONDS,
    }


web_dir = Path(__file__).parent.parent / "web"
if web_dir.exists():
    app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="web")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
