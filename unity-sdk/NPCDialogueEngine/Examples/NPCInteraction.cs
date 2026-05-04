using NPCDialogueEngine;
using NPCDialogueEngine.Models;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Example: Wire up a Unity UI to talk to NPCs.
/// Attach to a GameObject with NPCDialogueClient in the scene.
/// </summary>
public class NPCInteraction : MonoBehaviour
{
    [Header("References")]
    public NPCDialogueClient dialogueClient;
    public InputField messageInput;
    public Text dialogueText;
    public Text npcNameText;
    public Text moodText;
    public Button sendButton;
    public Button gossipButton;

    [Header("Active NPC")]
    public string activeNpcId;

    private void Start()
    {
        if (dialogueClient == null)
            dialogueClient = FindObjectOfType<NPCDialogueClient>();

        // Subscribe to events
        dialogueClient.OnDialogueReceived += HandleDialogueResponse;
        dialogueClient.OnGossipTriggered += HandleGossip;
        dialogueClient.OnError += HandleError;

        // Wire buttons
        sendButton.onClick.AddListener(OnSendClicked);
        gossipButton.onClick.AddListener(OnGossipClicked);

        // Load all NPCs
        dialogueClient.LoadNPCs((npcs) =>
        {
            Debug.Log($"[NPCInteraction] Loaded {npcs.Length} NPCs");
            if (npcs.Length > 0 && string.IsNullOrEmpty(activeNpcId))
            {
                activeNpcId = npcs[0].id;
                npcNameText.text = npcs[0].name;
                moodText.text = $"Mood: {npcs[0].mood}";
            }
        });
    }

    private void OnSendClicked()
    {
        if (string.IsNullOrEmpty(activeNpcId) || string.IsNullOrEmpty(messageInput.text))
            return;

        string message = messageInput.text;
        messageInput.text = "";

        AppendDialogue($"You: {message}");
        dialogueClient.TalkToNPC(activeNpcId, message);
    }

    private void OnGossipClicked()
    {
        dialogueClient.TriggerGossip();
    }

    private void HandleDialogueResponse(DialogueResponse response)
    {
        AppendDialogue($"\n{response.npc_name}: {response.message}");

        if (!string.IsNullOrEmpty(response.mood_change))
            moodText.text = $"Mood: {response.mood_change}";

        if (response.relationship_change != 0)
            Debug.Log($"[NPCInteraction] Relationship changed by {response.relationship_change:+0.00}");
    }

    private void HandleGossip(GossipEvent gossip)
    {
        AppendDialogue($"\n[Gossip] {gossip.source_npc_name} told {gossip.target_npc_name}: \"{gossip.content}\"");
    }

    private void HandleError(string error)
    {
        AppendDialogue($"\n[Error] {error}");
    }

    private void AppendDialogue(string text)
    {
        if (dialogueText != null)
            dialogueText.text += text + "\n";
    }

    /// <summary>
    /// Call this when a player walks near an NPC trigger zone.
    /// </summary>
    public void SetActiveNPC(string npcId, string npcName)
    {
        activeNpcId = npcId;
        if (npcNameText != null) npcNameText.text = npcName;
        dialogueText.text = $"[You approach {npcName}...]\n";

        // Load their memories to show context
        dialogueClient.GetMemories(npcId, 5, (memories) =>
        {
            Debug.Log($"[NPCInteraction] Loaded {memories.Length} memories for {npcName}");
        });
    }

    private void OnDestroy()
    {
        if (dialogueClient != null)
        {
            dialogueClient.OnDialogueReceived -= HandleDialogueResponse;
            dialogueClient.OnGossipTriggered -= HandleGossip;
            dialogueClient.OnError -= HandleError;
        }
    }
}
