import logging
from datetime import date
import streamlit as st
from agent import run
from answer import generate
from tools import appointment_guidance

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
st.set_page_config(page_title="智能口腔健康咨询助手", page_icon="🦷")
st.title("智能口腔健康咨询助手")
st.info("本系统仅提供口腔健康科普与就医指引，不构成医疗诊断或治疗建议。出现严重或紧急症状时，请及时前往医疗机构就诊。")
if "messages" not in st.session_state: st.session_state.messages=[]
if "booking" not in st.session_state: st.session_state.booking=False
with st.sidebar:
    st.header("课程演示")
    st.caption("来源为公开资料中文摘要。未配置模型时显示离线摘要。")
    if st.button("清空会话"):
        st.session_state.messages=[]; st.session_state.booking=False; st.session_state.pop("last_question",None); st.rerun()
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])
        if m.get("evidence"):
            with st.expander("参考资料"):
                for e in m["evidence"]:
                    st.markdown(f'- [{e["title"]}]({e["url"]}) · {e["section"]}')
        if m.get("trace"):
            with st.expander("工具调用过程"):
                st.write(m["trace"])
                if m.get("details"): st.write(m["details"])
q=st.chat_input("请输入口腔健康问题")
if q:
    st.session_state.messages.append({"role":"user","content":q})
    try:
        result=run(q,st.session_state.get("last_question"))
        evidence=result["evidence"]
        if result["intent"] in ("knowledge","symptom","care"):
            text=generate(result.get("resolved_query",q),evidence)
            if result.get("answer"): text += "\n\n" + result["answer"]
        else:
            text=result["answer"]
        st.session_state.booking=result["intent"]=="appointment"
        if st.session_state.booking:
            st.session_state.booking_service="正畸咨询" if any(w in q for w in ("正畸","牙套","矫正")) else "洁牙"
        if result["intent"] in ("knowledge","symptom","care"):
            st.session_state.last_question=result.get("resolved_query",q)[-600:]
        else:
            st.session_state.pop("last_question",None)
        st.session_state.messages.append({"role":"assistant","content":text,
            "evidence":evidence,"trace":result["trace"],"details":result.get("details",{})})
        logging.info("intent=%s tools=%s evidence=%s",result["intent"],result["trace"],
                     [(e["id"],e["similarity"]) for e in evidence])
    except (RuntimeError, ValueError, OSError) as exc:
        st.session_state.messages.append({"role":"assistant","content":"检索暂不可用，请先运行 python build_kb.py。"})
        logging.warning("request failed: %s",type(exc).__name__)
    st.rerun()
if st.session_state.booking:
    with st.form("booking_form"):
        st.subheader("模拟预约")
        service=st.selectbox("项目",["洁牙","正畸咨询"],index=1 if st.session_state.get("booking_service")=="正畸咨询" else 0)
        day=st.date_input("期望日期",min_value=date.today())
        period=st.selectbox("时段",["上午","下午"])
        confirm=st.form_submit_button("确认模拟预约")
    if confirm:
        result=appointment_guidance(service,day.isoformat(),period,True)
        if result["status"]=="completed":
            st.session_state.messages.append({"role":"assistant","content":f"模拟预约成功：{service}，{day}，{period}。仅为演示数据，不代表真实挂号。"})
            st.session_state.booking=False; st.rerun()
        else: st.warning("请检查预约信息。")
    if st.button("取消模拟预约"):
        st.session_state.booking=False; st.rerun()

