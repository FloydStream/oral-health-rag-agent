import unittest
from unittest.mock import patch
from llm import Settings
from safety import check_safety
from agent import identify_intent, run
from tools import appointment_guidance
from rag import search, load_sources

class CoreTests(unittest.TestCase):
    def setUp(self):
        p=patch("llm.get_settings",return_value=Settings("","",""))
        p.start()
        self.addCleanup(p.stop)
    def test_red_flags(self):
        self.assertEqual(check_safety("脸肿还发烧")["level"],"urgent")
        self.assertEqual(check_safety("吞咽困难")["level"],"emergency")
        self.assertEqual(check_safety("外伤出血不止")["level"],"emergency")
    def test_negation(self):
        self.assertIsNone(check_safety("没有发烧，也没有脸肿"))
    def test_boundaries(self):
        for q in ["要不要拔牙","帮我诊断一下","长期吃药"]:
            self.assertEqual(check_safety(q)["level"],"boundary")
    def test_intents(self):
        self.assertEqual(identify_intent("我想预约洗牙"),"appointment")
        self.assertEqual(identify_intent("牙线怎么用"),"care")
    def test_booking(self):
        self.assertEqual(appointment_guidance("洁牙")["status"],"needs_date")
        self.assertTrue(appointment_guidance("洁牙","2099-01-01","上午",True)["is_demo"])
    def test_retrieval(self):
        hits=search("牙龈刷牙出血")
        self.assertTrue(hits)
        self.assertTrue(all(h["url"].startswith("https://") for h in hits))
    def test_no_evidence(self):
        self.assertEqual(search("完全不相关的火星天气"),[])
    def test_sources(self):
        sources=load_sources()
        self.assertGreaterEqual(len(sources),30)
        self.assertEqual(len(sources),len({s["url"] for s in sources}))
    def test_workflow(self):
        self.assertEqual(run("我的牙要不要拔牙")["intent"],"safety")
        self.assertEqual(run("我想预约洗牙")["intent"],"appointment")
        self.assertTrue(run("最近刷牙牙龈出血")["evidence"])

