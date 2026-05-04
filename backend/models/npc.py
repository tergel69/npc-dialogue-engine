from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Mood(str, Enum):
    HAPPY = "happy"
    NEUTRAL = "neutral"
    SAD = "sad"
    ANGRY = "angry"
    FEARFUL = "fearful"
    EXCITED = "excited"
    SUSPICIOUS = "suspicious"
    FRIENDLY = "friendly"


class PersonalityTraits(BaseModel):
    openness: float = Field(default=0.5, ge=0.0, le=1.0)
    conscientiousness: float = Field(default=0.5, ge=0.0, le=1.0)
    extraversion: float = Field(default=0.5, ge=0.0, le=1.0)
    agreeableness: float = Field(default=0.5, ge=0.0, le=1.0)
    neuroticism: float = Field(default=0.5, ge=0.0, le=1.0)


class NPCCreate(BaseModel):
    name: str
    backstory: str = ""
    personality: PersonalityTraits = Field(default_factory=PersonalityTraits)
    occupation: str = ""
    quirks: list[str] = Field(default_factory=list)
    speech_style: str = ""
    location: str = ""


class NPCState(BaseModel):
    id: str
    name: str
    backstory: str
    personality: PersonalityTraits
    occupation: str
    quirks: list[str]
    speech_style: str
    location: str
    mood: Mood = Mood.NEUTRAL
    mood_intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    relationships: dict[str, float] = Field(default_factory=dict)
    opinions: dict[str, str] = Field(default_factory=dict)


class NPCUpdate(BaseModel):
    backstory: Optional[str] = None
    personality: Optional[PersonalityTraits] = None
    occupation: Optional[str] = None
    quirks: Optional[list[str]] = None
    speech_style: Optional[str] = None
    location: Optional[str] = None
    mood: Optional[Mood] = None
