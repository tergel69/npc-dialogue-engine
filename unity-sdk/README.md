# NPC Dialogue Engine — Unity SDK

C# client for integrating the Infinite NPC Dialogue Engine into Unity projects.

## Setup

1. Copy the `NPCDialogueEngine/` folder into your Unity project's `Assets/` directory
2. Start the NPC Dialogue Engine backend server
3. Add the `NPCDialogueClient` component to a GameObject in your scene
4. Set the `serverUrl` to point to your backend (default: `http://localhost:8000`)

## Quick Start

```csharp
using NPCDialogueEngine;
using NPCDialogueEngine.Models;

public class MyGame : MonoBehaviour
{
    private NPCDialogueClient client;

    void Start()
    {
        client = GetComponent<NPCDialogueClient>();
        client.playerName = "Hero";

        // Listen for dialogue
        client.OnDialogueReceived += (response) => {
            Debug.Log($"{response.npc_name}: {response.message}");
        };

        // Load existing NPCs
        client.LoadNPCs((npcs) => {
            Debug.Log($"Found {npcs.Length} NPCs");
        });
    }

    // Call this when player interacts with an NPC
    public void TalkToNPC(string npcId, string message)
    {
        client.TalkToNPC(npcId, message, (response) => {
            // Update your dialogue UI
            ShowDialogue(response.npc_name, response.message);

            // React to mood changes
            if (response.mood_change != null)
                UpdateNPCMood(npcId, response.mood_change);
        });
    }

    // Trigger background gossip (call periodically or on events)
    public void SimulateGossip()
    {
        client.TriggerGossip((gossip) => {
            Debug.Log($"{gossip.source_npc_name} told {gossip.target_npc_name} about {gossip.topic}");
        });
    }
}
```

## API Reference

### NPCDialogueClient

| Method | Description |
|--------|-------------|
| `CreateNPC(request, callback)` | Create a new NPC on the server |
| `LoadNPCs(callback)` | Fetch all NPCs |
| `GetNPC(npcId, callback)` | Get a specific NPC's state |
| `TalkToNPC(npcId, message, callback)` | Send dialogue to an NPC |
| `TalkToNPC(npcId, message, context, callback)` | Send dialogue with scene context |
| `TriggerGossip(callback)` | Trigger random NPC gossip |
| `TriggerGossip(sourceId, targetId, callback)` | Trigger gossip between specific NPCs |
| `GetMemories(npcId, limit, callback)` | Retrieve NPC memories |

### Events

| Event | Description |
|-------|-------------|
| `OnNPCCreated` | Fired when an NPC is created |
| `OnNPCsLoaded` | Fired when NPC list is loaded |
| `OnDialogueReceived` | Fired when dialogue response arrives |
| `OnGossipTriggered` | Fired when gossip occurs |
| `OnMemoriesLoaded` | Fired when memories are retrieved |
| `OnError` | Fired on API errors |

## Unreal Engine

For Unreal Engine (C++), use the REST API directly via `FHttpModule`:

```cpp
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"

void ATalkToNPC(FString NpcId, FString Message)
{
    auto Request = FHttpModule::Get().CreateRequest();
    Request->SetURL("http://localhost:8000/api/dialogue");
    Request->SetVerb("POST");
    Request->SetHeader("Content-Type", "application/json");

    FString Body = FString::Printf(
        TEXT("{\"npc_id\":\"%s\",\"player_message\":\"%s\",\"player_name\":\"Player\"}"),
        *NpcId, *Message);
    Request->SetContentAsString(Body);

    Request->OnProcessRequestComplete().BindLambda(
        [](FHttpRequestPtr Req, FHttpResponsePtr Res, bool bSuccess) {
            if (bSuccess && Res.IsValid())
                UE_LOG(LogTemp, Log, TEXT("NPC Response: %s"), *Res->GetContentAsString());
        });

    Request->ProcessRequest();
}
```
