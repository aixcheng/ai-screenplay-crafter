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
        super().__init__("StagingEngine", Config.LLM_TEMPERATURE_GENERATION, Config.LLM_MAX_TOKENS_GENERATION)

    def inject_staging(self, screenplay_yaml: str) -> str:
        """接收剧本 YAML，返回注入 staging 字段的版本"""
        prompt = (
            "## 原始剧本 YAML\n```yaml\n"
            + screenplay_yaml  # 不再截断，动态分批已控制大小
            + "\n```\n\n"
            + "请为每个 scene 注入 staging 字段。输出完整的、注入 staging 后的 YAML。"
            + "\n重要：不要用 ``` 包裹输出，直接输出纯 YAML。"
        )
        raw = self.call(STAGING_ENGINE_PROMPT, prompt)
        raw = self._clean_yaml(raw)

        # 尝试解析 + 重试
        for attempt in range(3):
            try:
                parsed = yaml.safe_load(raw)
                if parsed and self._has_staging(parsed):
                    return raw
                if attempt < 2:
                    raw = self._retry(raw, "输出缺少 staging 字段")
            except yaml.YAMLError as e:
                if attempt < 2:
                    raw = self._retry(raw, f"YAML 格式错误: {e}")
                else:
                    raise ValueError(f"空间调度 YAML 解析失败（已重试3次）: {e}")

        raise ValueError("空间调度失败：无法生成有效的 staging 字段")

    def _clean_yaml(self, raw: str) -> str:
        """彻底清理 YAML 中的 markdown 包裹和反引号"""
        raw = raw.strip()
        # 移除开头的 ```yaml 或 ```
        while raw.startswith("```"):
            first_newline = raw.find("\n")
            if first_newline > 0:
                raw = raw[first_newline + 1:]
            else:
                raw = raw[3:]
            raw = raw.strip()
        # 移除结尾的 ```
        while raw.endswith("```"):
            raw = raw[:-3].strip()
        return raw

    def _has_staging(self, parsed: dict) -> bool:
        """检查是否至少有一个场景包含 staging"""
        for act in parsed.get("play", {}).get("acts", []):
            for scene in act.get("scenes", []):
                if scene.get("staging"):
                    return True
        return False

    def _retry(self, prev_raw: str, error_msg: str) -> str:
        """带错误信息重试"""
        fix_prompt = (
            f"之前的 YAML 输出有问题：{error_msg}\n\n"
            f"请修正后重新输出完整的剧本 YAML（含 staging 字段）。"
            f"\n不要用 ``` 包裹，直接输出纯 YAML。"
        )
        raw = self.call(STAGING_ENGINE_PROMPT, fix_prompt)
        return self._clean_yaml(raw)
