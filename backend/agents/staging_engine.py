"""Agent ⑤: 空间调度 — 为每场戏注入角色站位、朝向、高低位"""
from backend.agents.base import AgentBase
from backend.config import Config
import yaml


STAGING_ENGINE_PROMPT = """你是一位经验丰富的舞台导演和电影分镜师。你的任务是为剧本的每场戏注入空间调度信息。

对于每场戏，请分析并输出：
1. **layout**: 场景空间布局的文字描述（门在哪、窗在哪、家具有什么）
2. **positions**: 每个出场角色的：
   - at: 具体位置（"窗边左侧"、"门口中央"、"桌后"）
   - facing: 朝向（指向其他角色ID，或 "观众"/"窗外"/"门口"）
   - posture: 姿态（"站立双手交叉"、"斜靠门框"、"坐姿前倾"）
   - level: 高低位（high/mid/low/ascending/descending）
     - high: 站在台阶/台上，俯视 → 权力高位
     - low: 跪/坐/蹲 → 权力低位
     - mid: 正常站立 → 平等
3. **props**: 道具位置和叙事意义
   - significance: weapon/clothing/furniture/symbolic/other
4. **continuity**: 与前一场景的空间延续性
   - carry_over: 说明角色位置如何从上一场过渡到本场

## 空间调度原则
- 距离载义：亲密关系站得近，敌对关系站得远
- 高低载权：站得高的人在此场景中占据权力优势
- 朝向载情：面对谁 = 关注谁，背对谁 = 拒绝/无视
- 每场戏至少有一个角色有明确的 level 标注
- 关键道具必须标注位置和叙事意义

输入是完整的剧本 YAML。输出是在原 YAML 的每个 scene 中补充 staging 字段后的完整剧本 YAML（不要 markdown 包裹）。
"""


class StagingEngine(AgentBase):
    """Agent ⑤: 为剧本注入空间调度信息"""

    def __init__(self):
        super().__init__("StagingEngine", Config.LLM_TEMPERATURE_GENERATION)

    def inject_staging(self, screenplay_yaml: str) -> str:
        """接收剧本 YAML，返回注入 staging 字段的版本"""
        prompt = (
            "## 原始剧本 YAML\n```yaml\n"
            + screenplay_yaml[:15000]
            + "\n```\n\n"
            + "请为每个 scene 注入 staging 字段。输出完整的、注入 staging 后的 YAML。"
        )
        raw = self.call(STAGING_ENGINE_PROMPT, prompt)
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        # 验证 YAML 可解析
        parsed = yaml.safe_load(raw)
        if not parsed:
            raise ValueError("空间调度输出无法解析为 YAML")

        # 验证至少有一个 staging 字段被注入
        has_staging = False
        for act in parsed.get("play", {}).get("acts", []):
            for scene in act.get("scenes", []):
                if "staging" in scene and scene["staging"]:
                    has_staging = True
                    break

        if not has_staging:
            raise ValueError("空间调度输出缺少 staging 字段")

        return raw
