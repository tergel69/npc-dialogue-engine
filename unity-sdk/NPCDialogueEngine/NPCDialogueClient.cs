using System;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using NPCDialogueEngine.Models;
using UnityEngine;
using UnityEngine.Networking;

namespace NPCDialogueEngine
{
    /// <summary>
    /// Unity client for the Infinite NPC Dialogue Engine API.
    /// Attach to a GameObject and configure the server URL.
    /// </summary>
    public class NPCDialogueClient : MonoBehaviour
    {
        [Header("Server Configuration")]
        [Tooltip("URL of the NPC Dialogue Engine backend (e.g. http://localhost:8000)")]
        public string serverUrl = "http://localhost:8000";

        [Header("Player Settings")]
        public string playerName = "Player";

        // ── Events ─────────────────────────────────────────
        public event Action<NPCState> OnNPCCreated;
        public event Action<NPCState[]> OnNPCsLoaded;
        public event Action<DialogueResponse> OnDialogueReceived;
        public event Action<GossipEvent> OnGossipTriggered;
        public event Action<Memory[]> OnMemoriesLoaded;
        public event Action<string> OnError;

        // ── NPC Management ─────────────────────────────────

        /// <summary>Create a new NPC on the server.</summary>
        public void CreateNPC(NPCCreateRequest request, Action<NPCState> callback = null)
        {
            StartCoroutine(PostRequest("/api/npcs", JsonUtility.ToJson(request), (json) =>
            {
                var npc = JsonUtility.FromJson<NPCState>(json);
                callback?.Invoke(npc);
                OnNPCCreated?.Invoke(npc);
            }));
        }

        /// <summary>Fetch all NPCs from the server.</summary>
        public void LoadNPCs(Action<NPCState[]> callback = null)
        {
            StartCoroutine(GetRequest("/api/npcs", (json) =>
            {
                var npcs = JsonHelper.FromJsonArray<NPCState>(json);
                callback?.Invoke(npcs);
                OnNPCsLoaded?.Invoke(npcs);
            }));
        }

        /// <summary>Get a specific NPC by ID.</summary>
        public void GetNPC(string npcId, Action<NPCState> callback = null)
        {
            StartCoroutine(GetRequest($"/api/npcs/{npcId}", (json) =>
            {
                var npc = JsonUtility.FromJson<NPCState>(json);
                callback?.Invoke(npc);
            }));
        }

        // ── Dialogue ───────────────────────────────────────

        /// <summary>Send a message to an NPC and receive their response.</summary>
        public void TalkToNPC(string npcId, string message, Action<DialogueResponse> callback = null)
        {
            var request = new DialogueRequest
            {
                npc_id = npcId,
                player_message = message,
                player_name = playerName
            };

            StartCoroutine(PostRequest("/api/dialogue", JsonUtility.ToJson(request), (json) =>
            {
                var response = JsonUtility.FromJson<DialogueResponse>(json);
                callback?.Invoke(response);
                OnDialogueReceived?.Invoke(response);
            }));
        }

        /// <summary>Send a message with additional scene context.</summary>
        public void TalkToNPC(string npcId, string message, string context, Action<DialogueResponse> callback = null)
        {
            var request = new DialogueRequest
            {
                npc_id = npcId,
                player_message = message,
                player_name = playerName,
                context = context
            };

            StartCoroutine(PostRequest("/api/dialogue", JsonUtility.ToJson(request), (json) =>
            {
                var response = JsonUtility.FromJson<DialogueResponse>(json);
                callback?.Invoke(response);
                OnDialogueReceived?.Invoke(response);
            }));
        }

        // ── Gossip ─────────────────────────────────────────

        /// <summary>Trigger a gossip event between two random NPCs.</summary>
        public void TriggerGossip(Action<GossipEvent> callback = null)
        {
            StartCoroutine(PostRequest("/api/dialogue/gossip", "{}", (json) =>
            {
                var gossip = JsonUtility.FromJson<GossipEvent>(json);
                callback?.Invoke(gossip);
                OnGossipTriggered?.Invoke(gossip);
            }));
        }

        /// <summary>Trigger gossip between specific NPCs.</summary>
        public void TriggerGossip(string sourceNpcId, string targetNpcId, Action<GossipEvent> callback = null)
        {
            string url = $"/api/dialogue/gossip?source_npc_id={sourceNpcId}&target_npc_id={targetNpcId}";
            StartCoroutine(PostRequest(url, "{}", (json) =>
            {
                var gossip = JsonUtility.FromJson<GossipEvent>(json);
                callback?.Invoke(gossip);
                OnGossipTriggered?.Invoke(gossip);
            }));
        }

        // ── Memories ───────────────────────────────────────

        /// <summary>Get recent memories for an NPC.</summary>
        public void GetMemories(string npcId, int limit = 10, Action<Memory[]> callback = null)
        {
            StartCoroutine(GetRequest($"/api/npcs/{npcId}/memories?limit={limit}", (json) =>
            {
                var memories = JsonHelper.FromJsonArray<Memory>(json);
                callback?.Invoke(memories);
                OnMemoriesLoaded?.Invoke(memories);
            }));
        }

        // ── HTTP Helpers ───────────────────────────────────

        private IEnumerator GetRequest(string path, Action<string> onSuccess)
        {
            using (var request = UnityWebRequest.Get(serverUrl + path))
            {
                yield return request.SendWebRequest();

                if (request.result != UnityWebRequest.Result.Success)
                {
                    string error = $"GET {path} failed: {request.error}";
                    Debug.LogError($"[NPCDialogue] {error}");
                    OnError?.Invoke(error);
                }
                else
                {
                    onSuccess?.Invoke(request.downloadHandler.text);
                }
            }
        }

        private IEnumerator PostRequest(string path, string jsonBody, Action<string> onSuccess)
        {
            using (var request = new UnityWebRequest(serverUrl + path, "POST"))
            {
                byte[] bodyRaw = Encoding.UTF8.GetBytes(jsonBody);
                request.uploadHandler = new UploadHandlerRaw(bodyRaw);
                request.downloadHandler = new DownloadHandlerBuffer();
                request.SetRequestHeader("Content-Type", "application/json");

                yield return request.SendWebRequest();

                if (request.result != UnityWebRequest.Result.Success)
                {
                    string error = $"POST {path} failed: {request.error}";
                    Debug.LogError($"[NPCDialogue] {error}");
                    OnError?.Invoke(error);
                }
                else
                {
                    onSuccess?.Invoke(request.downloadHandler.text);
                }
            }
        }
    }

    /// <summary>Helper for deserializing JSON arrays with Unity's JsonUtility.</summary>
    public static class JsonHelper
    {
        public static T[] FromJsonArray<T>(string json)
        {
            string wrapped = "{\"items\":" + json + "}";
            var wrapper = JsonUtility.FromJson<ArrayWrapper<T>>(wrapped);
            return wrapper.items;
        }

        [Serializable]
        private class ArrayWrapper<T>
        {
            public T[] items;
        }
    }
}
