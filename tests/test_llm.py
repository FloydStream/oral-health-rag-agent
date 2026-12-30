import pytest
from unittest.mock import patch, MagicMock
from llm import Settings, ModelError, ask_model

def test_missing_configuration():
    settings = Settings("", "", "")
    assert not settings.configured
    with pytest.raises(ModelError):
        ask_model("你好", settings)

@patch("llm.OpenAI")
def test_model_response(client):
    client.return_value.chat.completions.create.return_value.choices[0].message.content = "你好"
    assert ask_model("你好", Settings("test-key", "https://example.com/v1", "test-model")) == "你好"

