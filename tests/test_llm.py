import io
import json
import unittest
from unittest.mock import patch
from llm import Settings, ModelError, ask_model, choose_tool

class ModelTests(unittest.TestCase):
    def test_missing_configuration(self):
        with self.assertRaises(ModelError):
            ask_model("你好", Settings("", "", ""))

    @patch("llm.urlopen")
    def test_completion(self, request):
        request.return_value = io.BytesIO(json.dumps(
            {"choices":[{"message":{"content":"你好"}}]}).encode())
        self.assertEqual(ask_model("你好",Settings("test","https://example.com/v1","test")),"你好")

    @patch("llm.urlopen")
    def test_tool_call(self, request):
        request.return_value = io.BytesIO(json.dumps(
            {"choices":[{"message":{"tool_calls":[{"function":{"name":"oral_care"}}]}}]}).encode())
        self.assertEqual(choose_tool("牙线怎么用",Settings("test","https://example.com/v1","test")),"oral_care")

    @patch("llm.urlopen")
    def test_unknown_tool_rejected(self, request):
        request.return_value=io.BytesIO(json.dumps(
            {"choices":[{"message":{"tool_calls":[{"function":{"name":"unknown"}}]}}]}).encode())
        self.assertIsNone(choose_tool("牙线",Settings("test","https://example.com/v1","test")))

