from __future__ import annotations

from fastapi import APIRouter

from engine.dialogue import DialogueEngine
from engine.gossip import GossipEngine
from models.dialogue import DialogueRequest, DialogueResponse, GossipEvent

router = APIRouter(prefix="/api/dialogue", tags=["dialogue"])

dialogue_engine: DialogueEngine
gossip_engine: GossipEngine


def init(de: DialogueEngine, ge: GossipEngine) -> None:
    global dialogue_engine, gossip_engine
    dialogue_engine = de
    gossip_engine = ge


@router.post("", response_model=DialogueResponse)
async def talk_to_npc(req: DialogueRequest) -> DialogueResponse:
    return await dialogue_engine.generate_dialogue(
        npc_id=req.npc_id,
        player_message=req.player_message,
        player_name=req.player_name,
        context=req.context,
    )


@router.post("/gossip", response_model=GossipEvent)
async def trigger_gossip(
    source_npc_id: str | None = None,
    target_npc_id: str | None = None,
) -> GossipEvent:
    event = await gossip_engine.trigger_gossip(source_npc_id, target_npc_id)
    if event is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Need at least 2 NPCs for gossip")
    return event


@router.get("/gossip/log", response_model=list[GossipEvent])
async def gossip_log(limit: int = 20) -> list[GossipEvent]:
    return gossip_engine.get_gossip_log(limit=limit)
