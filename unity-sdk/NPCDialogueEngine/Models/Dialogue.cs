using System;
using System.Collections.Generic;

namespace NPCDialogueEngine.Models
{
    [Serializable]
    public class DialogueRequest
    {
        public string npc_id;
        public string player_message;
        public string player_name = "Player";
        public string context;
    }

    [Serializable]
    public class DialogueResponse
    {
        public string npc_id;
        public string npc_name;
        public string message;
        public string mood_change;
        public float relationship_change;
        public List<string> memories_formed;
        public string inner_thoughts;
    }

    [Serializable]
    public class GossipEvent
    {
        public string source_npc_id;
        public string source_npc_name;
        public string target_npc_id;
        public string target_npc_name;
        public string topic;
        public string content;
        public string opinion_formed;
    }
}
