"""剧本 YAML Schema v2.0 — Python 类型定义
所有 Agent 的输出必须符合此 Schema。
对应设计文档 §4.1。
"""
from typing import TypedDict, NotRequired, Literal


# ─── Enums ───
CharacterRole = Literal["protagonist", "antagonist", "supporting", "cameo"]
MonologueFlag = Literal["heavy", "moderate", "light", "none"]
ConflictType = Literal[
    "character_vs_character", "character_vs_self",
    "character_vs_society", "character_vs_nature",
    "character_vs_technology", "character_vs_fate",
]
SubplotType = Literal[
    "revenge", "romance", "mystery", "political",
    "coming_of_age", "redemption", "tragedy", "other",
]
SubplotStatus = Literal["kept", "trimmed", "removed"]
LocationType = Literal["indoor", "outdoor", "abstract"]
PropType = Literal["weapon", "clothing", "furniture", "symbolic", "other"]
PropUsage = Literal["active", "background", "symbolic"]
StagingLevel = Literal["high", "mid", "low", "ascending", "descending"]
DialogueMode = Literal["on_screen", "voice_over", "off_screen"]
AppearRole = Literal["speaker", "present", "mentioned"]
SubplotInvolvement = Literal["driver", "supporting", "obstacle"]
MotifType = Literal["visual", "auditory", "symbolic", "temporal"]
ThemeStrength = float
IntimacyLevel = int


# ─── Theme ───
class ThemeDict(TypedDict):
    """设计文档 §4.1: 主题注册"""
    id: str
    name: str
    weight: float
    description: str


# ─── Character ───
class ArcStepDict(TypedDict):
    """设计文档 §4.1: 性格弧光单步"""
    chapter: int
    state: str
    trigger: str | None


class CharacterDict(TypedDict):
    """设计文档 §4.1: 人物注册"""
    id: str
    name: str
    aliases: list[str]
    role: CharacterRole
    active_goal: str
    goal_established_in: str
    traits: list[str]
    pov_chapters: list[int]
    internal_monologue_flag: MonologueFlag
    arc: list[ArcStepDict]


# ─── Subplot ───
class SubplotDict(TypedDict):
    """设计文档 §4.1: 子情节注册"""
    id: str
    name: str
    type: SubplotType
    importance: float
    status: SubplotStatus


# ─── Scene ───
class StagingPositionDict(TypedDict):
    """设计文档 §4.1: 角色站位"""
    char: str
    at: str
    facing: str
    posture: str
    level: StagingLevel


class StagingPropDict(TypedDict):
    """设计文档 §4.1: 道具位置"""
    name: str
    at: str
    significance: PropType


class StagingContinuityDict(TypedDict):
    """设计文档 §4.1: 空间延续性"""
    previous_scene: str | None
    carry_over: str | None


class StagingDict(TypedDict):
    """设计文档 §4.1: 空间调度"""
    layout: str
    positions: list[StagingPositionDict]
    props: list[StagingPropDict]
    continuity: StagingContinuityDict


class ConflictDict(TypedDict):
    """设计文档 §4.1: 冲突标注"""
    type: ConflictType
    description: str
    stakes: str


class MonologueSourceDict(TypedDict):
    """设计文档 §4.1: 内心独白标记"""
    character: str
    original_text: str
    externalization: str


class DialogueDict(TypedDict):
    """设计文档 §4.1: 对话条目"""
    char: str
    line: str
    emotion: str
    action: str
    to: str | None
    mode: DialogueMode


class SceneDict(TypedDict):
    """设计文档 §4.1: 场景"""
    id: str
    location: str
    time: str
    conflict: ConflictDict
    themes: list[str]
    subplot: str
    cinematic_weight: float
    staging: NotRequired[StagingDict]
    internal_monologue_source: NotRequired[MonologueSourceDict]
    dialogues: list[DialogueDict]
    transitions: str


class ActDict(TypedDict):
    """设计文档 §4.1: 幕"""
    act: int
    title: str
    scenes: list[SceneDict]


# ─── Play (Top Level) ───
class AdaptedFromDict(TypedDict):
    novel: str
    chapters: list[int]


class MetadataDict(TypedDict):
    total_scenes: int
    total_characters: int
    generated_at: str
    kg_version: str


class PlayDict(TypedDict):
    """设计文档 §4.1: 剧本顶层结构"""
    title: str
    author: str
    adapted_from: AdaptedFromDict
    metadata: MetadataDict
    themes: list[ThemeDict]
    characters: list[CharacterDict]
    subplots: list[SubplotDict]
    acts: list[ActDict]
