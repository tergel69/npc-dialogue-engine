# Infinite NPC Dialogue Engine

> NPCs with persistent memories, dynamic personalities, and emergent gossip networks. **100% free — no API keys required.**

An engine that gives game NPCs the ability to **remember** past interactions, **form opinions**, and **gossip** with each other when the player isn't around. Features both a **web-based demo** and a **Unity/Unreal game engine SDK**.

![Python](https://img.shields.io/badge/Backend-Python%20%7C%20FastAPI-blue)
![ChromaDB](https://img.shields.io/badge/Memory-ChromaDB-green)
![Free](https://img.shields.io/badge/Cost-Free%20%C2%B7%20No%20API%20Keys-brightgreen)
![Unity](https://img.shields.io/badge/SDK-Unity%20C%23-purple)

## Features

### Core Engine
- **Big Five Personality Model** — Each NPC has configurable personality traits (Openness, Conscientiousness, Extraversion, Agreeableness, Neuroticism) that influence their dialogue style
- **Persistent Vector Memory** — ChromaDB-powered semantic memory storage. NPCs remember past conversations, observations, and gossip with relevance-based recall
- **Dynamic Mood System** — NPC moods shift based on interactions, affecting their tone and responses
- **Relationship Tracking** — NPCs form opinions and track relationship scores with the player and other NPCs
- **Personality-Driven Dialogue** — Sophisticated rule-based dialogue system that adapts to each NPC's personality, mood, memories, and relationships. No external APIs or costs
- **Gossip Network** — NPCs autonomously share information and form opinions about events and the player when the player isn't around. Information spreads and mutates through the network
- **Zero Cost** — Runs entirely locally with no API keys, subscriptions, or external services needed

### Web Demo
- Interactive chat interface with multiple NPCs
- Real-time gossip feed
- NPC personality/memory/relationship inspector
- Create custom NPCs with full personality configuration
- Dark fantasy RPG-themed UI

### Game Engine SDK
- **Unity** — Drop-in C# MonoBehaviour client with async coroutine-based API
- **Unreal** — REST API examples for C++ integration via `FHttpModule`
- Event-driven architecture for dialogue, gossip, and error handling

## Architecture

```
┌─────────────────────────────────────────┐
│           Game / Web Client             │
│  (Unity C# SDK / Web UI / Unreal C++)   │
└──────────────┬──────────────────────────┘
               │ REST API
┌──────────────▼──────────────────────────┐
│         FastAPI Backend                 │
│                                         │
│  ┌──────────┐  ┌──────────┐  ┌────────┐│
│  │Personality│  │ Dialogue │  │ Gossip ││
│  │  Engine   │  │  Engine  │  │ Engine ││
│  └─────┬────┘  └────┬─────┘  └───┬────┘│
│        │            │             │      │
│  ┌─────▼────────────▼─────────────▼────┐│
│  │         Memory Store (ChromaDB)     ││
│  │       Vector Similarity Search      ││
│  └─────────────────────────────────────┘│
└─────────────────────────────────────────┘
```

## Quick Start

### Prerequisites
- Python 3.10+
- That's it! No API keys needed.

### 1. Install & Run

```bash
cd backend
pip install -r requirements.txt
python main.py
```

The server starts at `http://localhost:8000` with the web UI.

### 2. Open the Web UI

Navigate to `http://localhost:8000` in your browser. Five demo NPCs are pre-loaded:

| NPC | Occupation | Personality |
|-----|-----------|-------------|
| Elara the Innkeeper | Innkeeper | Warm, outgoing, motherly |
| Grim Thornwall | Blacksmith | Gruff, reserved, disciplined |
| Lyssa Moonwhisper | Herbalist & Mage | Mysterious, imaginative, dreamy |
| Captain Aldric Voss | Guard Captain | Formal, organized, authoritative |
| Pip Quickfingers | Traveling Merchant | Charming, fast-talking, spontaneous |

## API Reference

### NPCs

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/npcs` | `POST` | Create a new NPC |
| `/api/npcs` | `GET` | List all NPCs |
| `/api/npcs/{id}` | `GET` | Get NPC state |
| `/api/npcs/{id}` | `PATCH` | Update NPC |
| `/api/npcs/{id}` | `DELETE` | Delete NPC |
| `/api/npcs/{id}/memories` | `GET` | Get NPC memories |
| `/api/npcs/{id}/memories/search` | `POST` | Semantic memory search |
| `/api/npcs/{id}/memories/count` | `GET` | Count memories |

### Dialogue

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dialogue` | `POST` | Talk to an NPC |
| `/api/dialogue/gossip` | `POST` | Trigger gossip between NPCs |
| `/api/dialogue/gossip/log` | `GET` | View gossip history |

### Health

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | `GET` | Server status |

## Unity Integration

See the [Unity SDK documentation](unity-sdk/README.md) for setup instructions and code examples.

## Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `CHROMA_PERSIST_DIR` | `./chroma_data` | ChromaDB data directory |
| `GOSSIP_INTERVAL_SECONDS` | `60` | Seconds between automatic gossip events |
| `MAX_MEMORY_RESULTS` | `10` | Max memories returned per query |

## How It Works

### Dialogue System
The dialogue engine uses a sophisticated template system driven by NPC personality traits, mood, relationship history, and memories. Each NPC responds differently based on their Big Five personality profile — a gruff blacksmith with low agreeableness will respond to threats differently than a warm innkeeper with high extraversion. The system detects conversation topics (greetings, trade, quests, gossip, combat, etc.) and selects appropriate response templates, then fills them with personality-aware content.

### Memory System
When a player talks to an NPC, the interaction is stored as a vector embedding in ChromaDB. When the NPC responds, it queries semantically relevant memories — not just recent ones, but ones that are *contextually similar* to the current conversation. This means an NPC will naturally bring up related past events.

### Gossip System
A background task periodically picks two NPCs and has them "gossip." The speaking NPC shares memories (potentially distorted or exaggerated based on personality), and the listening NPC forms opinions. This creates emergent narrative: the bartender might warn you about the blacksmith's mood because she heard gossip about your earlier interaction.

### Personality Influence
The Big Five personality model influences:
- **Openness**: How willing the NPC is to share information and explore new topics
- **Conscientiousness**: How organized and detail-oriented their responses are
- **Extraversion**: How talkative and enthusiastic they are
- **Agreeableness**: How friendly vs. confrontational they are
- **Neuroticism**: How emotionally reactive they are to events

## License

MIT
