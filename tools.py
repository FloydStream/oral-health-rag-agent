"""Agent 可调用的 Python 工具。"""
from rag import search

def search_knowledge(question, top_k=5):
    return {"evidence":search(question, top_k=top_k), "status":"ok"}

def symptom_guidance(question):
    import re
    words = ["牙痛","牙疼","牙龈出血","出血","肿胀","脸肿","敏感","牙齿松动","溃疡"]
    duration = re.search(r"(?:一|二|三|四|五|六|七|两|几|\d+)(?:天|周|星期|个月|年)", question)
    return {"symptoms":[w for w in words if w in question],
            "duration":duration.group() if duration else "未说明",
            "severity":"严重" if any(w in question for w in ["剧烈","严重","受不了","睡不着"]) else "未说明",
            "guidance":"持续或加重的症状建议到口腔科检查。",
            **search_knowledge(question)}

def oral_care(question):
    return search_knowledge(question)

def appointment_guidance(service=None, date=None, period=None, confirmed=False):
    from datetime import date as today
    if service not in ("洁牙","正畸咨询"): return {"status":"needs_service"}
    if not date: return {"status":"needs_date"}
    try:
        if today.fromisoformat(date)<today.today(): return {"status":"invalid_date"}
    except ValueError: return {"status":"invalid_date"}
    if period not in ("上午","下午"): return {"status":"needs_period"}
    if not confirmed: return {"status":"confirm"}
    return {"status":"completed","is_demo":True,"service":service,"date":date,"period":period}

