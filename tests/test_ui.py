"""Streamlit 页面集成测试，需先运行 build_kb.py。"""
import unittest
from unittest.mock import patch
from llm import Settings
from pathlib import Path
from streamlit.testing.v1 import AppTest

class UITests(unittest.TestCase):
    @patch("llm.get_settings",return_value=Settings("","",""))
    def test_conversation_and_booking(self, settings):
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=30).run()
        for q in ["最近刷牙的时候牙龈老是出血，是怎么回事？","那怎么护理","多久一次呢",
                  "多久洗一次牙比较合适？","我的牙齿坏了，要不要拔掉？","脸肿还发烧","我想预约正畸"]:
            app.chat_input[0].set_value(q).run()
            self.assertEqual(len(app.exception),0)
        self.assertEqual(app.selectbox[0].value,"正畸咨询")
        next(b for b in app.button if b.label=="确认模拟预约").click().run()
        self.assertEqual(len(app.exception),0)
        self.assertIn("模拟预约成功：正畸咨询",app.session_state["messages"][-1]["content"])
