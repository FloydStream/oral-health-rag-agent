import streamlit as st
from llm import get_settings, ask_model, ModelError

st.set_page_config(page_title="智能口腔健康咨询助手", page_icon="🦷", layout="centered")
st.title("智能口腔健康咨询助手")
st.caption("课程设计 · 第一天基础版本")
st.info("本系统仅提供口腔健康科普与就医指引，不构成医疗诊断或治疗建议。出现严重或紧急症状时，请及时前往医疗机构就诊。")
settings = get_settings()
if not settings.configured:
    st.warning("请在项目的 .env 文件中配置模型 API。配置方法见 README。")
with st.sidebar:
    st.header("会话")
    if st.button("清空对话"):
        st.session_state.messages = []
        st.rerun()
    st.caption("当前版本用于验证页面和模型连接。知识库与工具将在后续阶段实现。")
if "messages" not in st.session_state:
    st.session_state.messages = []
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])
question = st.chat_input("输入连接测试问题，例如：你好", disabled=not settings.configured)
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("正在请求模型"):
                answer = ask_model(question, settings)
            st.write(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})
        except ModelError as exc:
            st.error(str(exc))

