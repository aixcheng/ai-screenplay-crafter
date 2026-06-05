"""测试 AgentBase 的 retry 和 JSON 解析"""
import json
import pytest
from unittest.mock import patch, MagicMock
from backend.agents.base import AgentBase


class TestAgentBase:
    def test_parse_json_direct(self):
        result = AgentBase.parse_json_output('{"key": "value"}')
        assert result == {"key": "value"}

    def test_parse_json_from_markdown(self):
        result = AgentBase.parse_json_output('```json\n{"key": "value"}\n```')
        assert result == {"key": "value"}

    def test_parse_json_from_plain_code_block(self):
        result = AgentBase.parse_json_output('```\n{"a": 1}\n```')
        assert result == {"a": 1}

    def test_parse_json_invalid_raises(self):
        with pytest.raises(ValueError, match="无法从输出中解析 JSON"):
            AgentBase.parse_json_output("这不是 JSON")

    @patch("backend.agents.base.OpenAI")
    def test_retry_on_failure(self, mock_openai_class):
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create.side_effect = [
            Exception("网络错误"),
            Exception("超时"),
            MagicMock(choices=[MagicMock(message=MagicMock(content="success"))]),
        ]
        agent = AgentBase("test")
        result = agent.call("system", "user")
        assert result == "success"
        assert mock_client.chat.completions.create.call_count == 3

    @patch("backend.agents.base.OpenAI")
    def test_retry_exhausted_raises(self, mock_openai_class):
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception("持续失败")
        agent = AgentBase("test")
        with pytest.raises(RuntimeError, match="已重试 3 次"):
            agent.call("system", "user")

    def test_chunk_text_short(self):
        agent = AgentBase("test")
        result = agent._chunk_text("短文本", chunk_size=8000)
        assert len(result) == 1

    def test_chunk_text_long(self):
        agent = AgentBase("test")
        long_text = "A" * 100 + "\n" + "B" * 100
        result = agent._chunk_text(long_text, chunk_size=150)
        assert len(result) >= 1
