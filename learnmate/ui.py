"""第三十一课：Streamlit 界面，只通过 HTTP 调用业务接口。"""
import os
from uuid import uuid4

import httpx
import streamlit as st
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
BASE_URL = os.getenv("LEARNMATE_API_BASE", "http://127.0.0.1:8000")
TOKEN = os.getenv("LEARNMATE_API_TOKEN", "")

st.set_page_config(page_title="LearnMate · 学习助手", page_icon="🎋", layout="wide")


def api(method, path, **kwargs):
    headers = kwargs.pop("headers", {})
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    try:
        with httpx.Client(base_url=BASE_URL, timeout=180, trust_env=False) as client:
            response = client.request(method, path, headers=headers, **kwargs)
        if not response.is_success:
            try:
                detail = response.json().get("detail", "请求失败")
            except ValueError:
                detail = "服务暂时不可用"
            st.error(f"操作失败：{detail}")
            return None
        return response.json()
    except httpx.RequestError:
        st.error("无法连接学习助手服务，请先启动后端。")
        return None


st.title("🎋 LearnMate")
st.caption("带着自己的资料提问，把学习目标变成具体行动。")
health = api("GET", "/health")
if health is None:
    st.stop()
if health["mode"] == "demo":
    st.info("当前为离线演示：问答展示检索原文，计划使用示例模板，不调用付费模型。")

with st.sidebar:
    st.subheader("我的学习空间")
    sessions = api("GET", "/sessions") or []
    session_options = {"新对话": None, **{f"{s['title']} · {s['id'][:6]}": s["id"] for s in sessions}}
    selected = st.selectbox("选择对话", list(session_options))
    if st.session_state.get("selected_label") != selected:
        st.session_state["active_session"] = session_options[selected]
        st.session_state["selected_label"] = selected
        st.session_state.pop("last_answer", None)
    if st.button("开始新对话"):
        st.session_state["active_session"] = None
        st.session_state.pop("last_answer", None)
    current_session = st.session_state.get("active_session")
    st.caption("个人单空间应用，请勿将共享访问令牌当作多用户账号系统。")

chat_tab, docs_tab, plan_tab, records_tab, agent_tab, actions_tab = st.tabs(
    ["资料问答", "知识库", "学习计划", "学习记录", "任务助手", "待确认"])

with chat_tab:
    documents = api("GET", "/documents") or []
    sources = [d["source"] for d in documents if d["status"] == "ready"]
    c1, c2 = st.columns(2)
    source = c1.selectbox("资料范围", ["全部资料"] + sources)
    strategy = c2.selectbox("检索方式", ["hybrid", "vector", "keyword"],
                           format_func=lambda x: {"hybrid": "混合检索", "vector": "语义检索", "keyword": "关键词检索"}[x])
    if current_session:
        for message in api("GET", f"/sessions/{current_session}/messages") or []:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    with st.form("chat_form", clear_on_submit=True):
        question = st.text_area("你的问题", placeholder="例如：函数没有显式 return 时返回什么？")
        submitted = st.form_submit_button("查找资料并回答", type="primary")
    if submitted and question.strip():
        with st.spinner("正在检索资料……"):
            result = api("POST", "/chat", json={"question": question, "session_id": current_session,
                "source": None if source == "全部资料" else source, "strategy": strategy})
        if result:
            st.session_state["last_answer"] = result
            st.session_state["active_session"] = result["session_id"]
            st.rerun()
    result = st.session_state.get("last_answer")
    if result:
        st.caption("引用编号检查不能保证事实正确，请结合来源核验。")
        for citation in result["citations"]:
            with st.expander(f"[{citation['label']}] {citation['source']} · 页码 {citation.get('page_number', '不适用')}"):
                st.text(citation["text"])

with docs_tab:
    uploads = st.file_uploader("上传学习资料", type=["txt", "md", "pdf"], accept_multiple_files=True)
    if st.button("导入选中的资料"):
        for upload in uploads:
            with st.spinner(f"正在处理 {upload.name}……"):
                result = api("POST", "/documents", files={"file": (upload.name, upload.getvalue(), upload.type)})
            if result:
                st.success(f"{upload.name}：已索引 {result['chunk_count']} 个片段")
                for warning in result.get("warnings", []):
                    st.warning(str(warning))
        st.rerun()
    for document in documents:
        with st.expander(f"{document['source']} · {document['status']} · {document['chunk_count']} 个片段"):
            if document.get("error"):
                st.warning(document["error"])
            st.json(document.get("warnings", []))
            if st.button("重试处理", key="retry_" + document["id"]):
                api("POST", f"/documents/{document['id']}/retry")
                st.rerun()
            confirmed = st.checkbox("确认删除这份资料及其索引", key="check_" + document["id"])
            if st.button("删除资料", key="delete_" + document["id"], disabled=not confirmed):
                api("DELETE", f"/documents/{document['id']}?confirm=true")
                st.rerun()

with plan_tab:
    with st.form("plan_form"):
        goal = st.text_area("学习目标", placeholder="说明已有基础，以及希望完成的具体练习")
        minutes = st.number_input("本次可用时间（分钟）", min_value=1, max_value=600, value=90)
        create = st.form_submit_button("生成计划草案", type="primary")
    if create and goal.strip():
        result = api("POST", "/plans", json={"goal": goal, "daily_minutes": minutes})
        if result:
            st.json(result["payload"]["plan"])
            st.success("草案已生成，请到“待确认”检查后保存。")
    st.subheader("已保存计划")
    for plan in api("GET", "/plans") or []:
        with st.expander(plan["topic"]):
            for step in plan["steps"]:
                st.write(f"- {step['title']}：{step['minutes']} 分钟")

with records_tab:
    stats = api("GET", "/statistics") or {}
    a, b, c = st.columns(3)
    a.metric("记录数量", stats.get("record_count", 0))
    b.metric("累计分钟", stats.get("total_minutes", 0))
    c.metric("累计小时", stats.get("total_hours", 0))
    with st.form("record_form", clear_on_submit=True):
        topic = st.text_input("学习主题")
        minutes = st.number_input("已学习分钟数", min_value=1, max_value=1440, value=30)
        save = st.form_submit_button("保存学习记录")
    if save and topic.strip():
        result = api("POST", "/records", json={"topic": topic, "minutes": minutes},
                     headers={"Idempotency-Key": str(uuid4())})
        if result:
            st.rerun()
    records = api("GET", "/records") or []
    st.dataframe(records, width="stretch", hide_index=True)
    if records:
        labels = {f"{r['topic']} · {r['minutes']} 分钟 · {r['id'][:6]}": r["id"] for r in records}
        chosen = st.selectbox("要删除的记录", list(labels))
        if st.button("申请删除记录"):
            api("DELETE", "/records/" + labels[chosen])
            st.info("已生成删除提议，请到待确认区核对。")

with agent_tab:
    with st.form("agent_form"):
        task = st.text_area("描述需要帮助的任务", placeholder="例如：记录学习 Python函数 30 分钟，或：统计我的学习时长")
        run = st.form_submit_button("处理任务", type="primary")
    if run and task.strip():
        result = api("POST", "/agent", json={"question": task})
        if result:
            st.markdown(result["answer"])
            with st.expander("查看工具执行结果"):
                st.json(result["steps"])

with actions_tab:
    actions = api("GET", "/actions") or []
    if not actions:
        st.caption("目前没有待确认操作。")
    for action in actions:
        with st.expander(f"{action['kind']} · {action['id'][:8]}", expanded=True):
            st.json(action["payload"])
            yes, no = st.columns(2)
            if yes.button("确认执行", key="yes_" + action["id"]):
                if api("POST", f"/actions/{action['id']}/confirm", json={"confirm": True}):
                    st.rerun()
            if no.button("取消操作", key="no_" + action["id"]):
                if api("POST", f"/actions/{action['id']}/cancel"):
                    st.rerun()
