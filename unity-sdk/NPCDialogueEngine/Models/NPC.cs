using System;
using System.Collections.Generic;

namespace NPCDialogueEngine.Models
{
    [Serializable]
    public class PersonalityTraits
    {
        public float openness = 0.5f;
        public float conscientiousness = 0.5f;
        public float extraversion = 0.5f;
        public float agreeableness = 0.5f;
        public float neuroticism = 0.5f;
    }

    [Serializable]
    public class NPCCreateRequest
    {
        public string name;
        public string backstory = "";
        public PersonalityTraits personality = new PersonalityTraits();
        public string occupation = "";
        public List<string> quirks = new List<string>();
        public string speech_style = "";
        public string location = "";
    }

    [Serializable]
    public class NPCState
    {
        public string id;
        public string name;
        public string backstory;
        public PersonalityTraits personality;
        public string occupation;
        public List<string> quirks;
        public string speech_style;
        public string location;
        public string mood;
        public float mood_intensity;
        public Dictionary<string, float> relationships;
        public Dictionary<string, string> opinions;
    }

    [Serializable]
    public class NPCUpdateRequest
    {
        public string backstory;
        public PersonalityTraits personality;
        public string occupation;
        public List<string> quirks;
        public string speech_style;
        public string location;
        public string mood;
    }
}
