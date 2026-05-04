using System;
using System.Collections.Generic;

namespace NPCDialogueEngine.Models
{
    [Serializable]
    public class Memory
    {
        public string id;
        public string npc_id;
        public string memory_type;
        public string content;
        public string importance;
        public string emotional_tone;
        public List<string> related_entities;
        public string timestamp;
        public string source_npc;
    }

    [Serializable]
    public class MemoryQuery
    {
        public string npc_id;
        public string query;
        public int limit = 5;
        public List<string> memory_types;
    }
}
