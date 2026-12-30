import unittest
from unittest.mock import patch
from answer import generate
from llm import Settings, ModelError

EVIDENCE = [{"title":"示例资料","text":"使用牙线时动作轻柔。"}]
CONFIGURED = Settings("test","https://example.com/v1","test")
OFFLINE = Settings("","","")

class AnswerTests(unittest.TestCase):
    def test_no_evidence(self):
        self.assertIn("没有找到",generate("牙线",[]))

    @patch("answer.get_settings",return_value=OFFLINE)
    def test_offline_label(self, settings):
        self.assertIn("离线资料摘要",generate("牙线",EVIDENCE))

    @patch("answer.get_settings",return_value=CONFIGURED)
    @patch("answer.ask_model",return_value="使用牙线时动作轻柔。[1]")
    def test_valid_citation(self, model, settings):
        self.assertIn("[1]",generate("牙线",EVIDENCE))

    @patch("answer.get_settings",return_value=CONFIGURED)
    @patch("answer.ask_model",return_value="使用牙线。[9]")
    def test_invalid_citation(self, model, settings):
        self.assertIn("引用校验失败",generate("牙线",EVIDENCE))

    @patch("answer.get_settings",return_value=CONFIGURED)
    @patch("answer.ask_model",return_value="你必须拔牙。[1]")
    def test_unsafe_output(self, model, settings):
        self.assertIn("未通过安全检查",generate("牙线",EVIDENCE))

    @patch("answer.get_settings",return_value=CONFIGURED)
    @patch("answer.ask_model",side_effect=ModelError("error"))
    def test_api_error(self, model, settings):
        self.assertIn("模型请求失败",generate("牙线",EVIDENCE))
