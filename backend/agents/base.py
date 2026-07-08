"""Agent 基类：封装 DeepSeek API 调用、指数退避 retry、结构化输出"""
import json
import time
from typing import Optional
from openai import OpenAI
from backend.config import Config


class AgentBase:
    """所有 6 个 Agent 的基类"""

    def __init__(self, agent_name: str, temperature: float = None,
                 max_tokens: int = None):
        self.name = agent_name
        self.temperature = temperature or Config.LLM_TEMPERATURE_ANALYSIS
        self.max_tokens = max_tokens or Config.LLM_MAX_TOKENS_ANALYSIS
        self.client = OpenAI(
            api_key=Config.DEEPSEEK_API_KEY,
            base_url=Config.DEEPSEEK_BASE_URL,
        )

    def _build_messages(self, system_prompt: str, user_prompt: str) -> list[dict]:
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    def call(self, system_prompt: str, user_prompt: str,
             response_format: Optional[dict] = None) -> str:
        """调用 LLM，含 3 次指数退避 retry"""
        messages = self._build_messages(system_prompt, user_prompt)
        last_error = None

        for attempt in range(Config.MAX_RETRIES):
            try:
                kwargs = {
                    "model": Config.DEEPSEEK_MODEL,
                    "messages": messages,
                    "temperature": self.temperature,
                    "max_tokens": self.max_tokens,
                }
                if response_format:
                    kwargs["response_format"] = response_format

                resp = self.client.chat.completions.create(**kwargs)
                return resp.choices[0].message.content

            except Exception as e:
                last_error = e
                if attempt < Config.MAX_RETRIES - 1:
                    delay = Config.RETRY_BASE_DELAY ** (attempt + 1)
                    time.sleep(delay)
                else:
                    raise RuntimeError(
                        f"[{self.name}] LLM 调用失败（已重试 {Config.MAX_RETRIES} 次）: {last_error}"
                    )

    @staticmethod
    def parse_json_output(raw: str, agent_name: str = "unknown") -> dict:
        """从 LLM 文本输出中提取 JSON"""
        raw = raw.strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass
        if "```json" in raw:
            start = raw.index("```json") + 7
            end = raw.index("```", start)
            return json.loads(raw[start:end])
        if "```" in raw:
            start = raw.index("```") + 3
            end = raw.index("```", start)
            return json.loads(raw[start:end])
        raise ValueError(f"[{agent_name}] 无法从输出中解析 JSON: {raw[:200]}...")

    def _chunk_text(self, text: str, chunk_size: int = 8000) -> list[str]:
        """将长文本按 chunk_size 分段，在段落边界切割"""
        if len(text) <= chunk_size:
            return [text]
        chunks = []
        current = ""
        for paragraph in text.split("\n"):
            if len(current) + len(paragraph) > chunk_size and current:
                chunks.append(current)
                current = paragraph
            else:
                current += "\n" + paragraph if current else paragraph
        if current:
            chunks.append(current)
        return chunks
