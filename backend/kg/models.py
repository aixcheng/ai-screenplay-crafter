"""知识图谱节点和关系 Python 数据类 — 设计文档 §5.1-5.2: 8 节点 + 10 关系"""
from dataclasses import dataclass, field
from typing import Optional


# ─── 8 种节点 ───
@dataclass
class PersonNode:
    id: str
    name: str
    aliases: list[str] = field(default_factory=list)
    role: str = "supporting"
    traits: list[str] = field(default_factory=list)
    active_goal: str = ""
    pov_chapters: list[int] = field(default_factory=list)


@dataclass
class SceneNode:
    id: str
    location: str
    time: str
    act_number: int = 1
    conflict_type: str = ""
    conflict_stakes: str = ""
    cinematic_weight: float = 0.5
    staging_data: Optional[dict] = None
    continuity_prev: str = ""
    continuity_note: str = ""


@dataclass
class ArcEventNode:
    chapter: int
    description: str
    trigger: str
    before_state: str
    after_state: str


@dataclass
class LocationNode:
    name: str
    type: str = "indoor"
    parent_location: str = ""


@dataclass
class PropNode:
    name: str
    type: str = "other"
    significance: str = ""


@dataclass
class ThemeNode:
    name: str
    weight: float = 0.5
    description: str = ""


@dataclass
class SubplotNode:
    name: str
    type: str = "other"
    importance: float = 0.5
    status: str = "kept"


@dataclass
class MotifNode:
    name: str
    type: str = "visual"
    occurrences: list[str] = field(default_factory=list)


# ─── 10 种关系 ───
@dataclass
class RelatesTo:
    type: str
    intimacy: int


@dataclass
class AppearsIn:
    role: str  # speaker | present | mentioned


@dataclass
class ContainsProp:
    usage: str  # active | background | symbolic


@dataclass
class ReflectsTheme:
    strength: float


@dataclass
class InvolvedIn:
    role: str  # driver | supporting | obstacle
