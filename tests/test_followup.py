import unittest
from unittest.mock import patch
from llm import Settings
from agent import run
from safety import check_safety

class FollowupTests(unittest.TestCase):
    def setUp(self):
        p=patch("llm.get_settings",return_value=Settings("","",""))
        p.start()
        self.addCleanup(p.stop)
    def test_injury_bleeding(self):
        self.assertEqual(check_safety("牙被撞了，嘴里一直流血")["level"],"urgent")
    def test_severe_pain(self):
        self.assertEqual(check_safety("牙疼得厉害")["level"],"urgent")
    def test_followup_red_flag(self):
        self.assertEqual(run("那现在发烧了","我脸肿了")["intent"],"safety")
    def test_three_turns(self):
        first=run("刷牙牙龈出血")
        second=run("那怎么护理",first["resolved_query"])
        third=run("多久一次呢",second["resolved_query"])
        self.assertIn("牙龈出血",third["resolved_query"])
        self.assertIn("那怎么护理",third["resolved_query"])
    def test_symptom_details(self):
        result=run("牙痛三天了")
        self.assertEqual(result["details"]["duration"],"三天")
    def test_cleaning_frequency_retrieves_cleaning_source(self):
        from rag import search
        hits=search("多久洗一次牙比较合适？")
        self.assertTrue(hits)
        self.assertIn("doc_035",[h["document_id"] for h in hits[:2]])
