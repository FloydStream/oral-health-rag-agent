from safety import check_safety
import tools

def identify_intent(question):
    if any(w in question for w in ["预约","挂号"]): return "appointment"
    if any(w in question for w in ["出血","牙痛","牙疼","肿","敏感","松动","溃疡"]): return "symptom"
    if any(w in question for w in ["刷牙","牙线","牙间刷","饮食","护理","清洁"]): return "care"
    if question.strip() in ("你好","嗨","谢谢"): return "chat"
    if any(w in question for w in ["口腔","牙","洁牙","正畸","龋","牙龈"]): return "knowledge"
    return "out_of_scope"

def run(question, previous_question=None, use_model_routing=True):
    # 对简短追问补充上一轮问题，避免将预约等状态混入无关请求。
    if previous_question and len(question)<=12 and (question.startswith(("那","这个")) or question in ("多久一次呢","多久一次","怎么护理","怎么办","为什么呢")):
        question = previous_question[-600:] + "；追问：" + question
    # 追问合并后再次识别风险，例如先说脸肿，下一轮补充发烧。
    risk = check_safety(question)
    if risk: return {"intent":"safety","answer":risk["answer"],"risk":risk["level"],"trace":["安全规则"],"evidence":[]}
    intent = identify_intent(question)
    # 仅对口腔相关请求调用模型路由；安全检查始终先执行。
    selected=None
    if use_model_routing and intent in ("knowledge","symptom","appointment","care"):
        from llm import get_settings, choose_tool
        settings=get_settings()
        selected=choose_tool(question,settings) if settings.configured else None
        routes={"search_knowledge":"knowledge","symptom_guidance":"symptom",
                "appointment_guidance":"appointment","oral_care":"care"}
        if selected in routes:
            intent=routes[selected]
    trace = ["意图识别："+intent, "模型工具选择："+selected if selected else "规则路由"]
    if intent == "appointment":
        return {"intent":intent,"answer":"请选择模拟预约项目、日期和时段。","trace":trace+["预约指引"],"evidence":[]}
    if intent in ("chat","out_of_scope"):
        return {"intent":intent,"answer":"你好，我可以提供口腔健康科普和就医指引。" if intent=="chat" else "这个问题超出本助手的口腔科普范围。","trace":trace,"evidence":[]}
    if intent == "symptom":
        result=tools.symptom_guidance(question); trace+=["症状咨询","知识检索"]
        if any(w in question for w in ["护理","刷牙","牙线"]):
            care=tools.oral_care(question); trace+=["口腔护理"]
            result["evidence"] += [e for e in care["evidence"] if e["id"] not in {x["id"] for x in result["evidence"]}]
    elif intent == "care":
        result=tools.oral_care(question); trace+=["口腔护理","知识检索"]
    else:
        result=tools.search_knowledge(question); trace+=["知识检索"]
    return {"intent":intent,"resolved_query":question,"evidence":result["evidence"],"trace":trace,
            "details":{k:result[k] for k in ("symptoms","duration","severity") if k in result},
            "answer":result.get("guidance","")}

