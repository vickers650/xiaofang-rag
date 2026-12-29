import json
from datetime import datetime
import time   # ⭐ 独立导入 time 模块

import streamlit as st
import requests
import os

st.markdown("""
    <style>
    div[data-testid="stToast"] {
        position: fixed !important;
        top: 100px !important;
        left: 50% !important;
        transform: translateX(-50%) !important;
        right: auto !important;
        bottom: auto !important;
        z-index: 999999 !important;
    }
    </style>
""", unsafe_allow_html=True)

# ⭐ 保持会话（cookie 自动携带）
if "http_session" not in st.session_state:
    st.session_state.http_session = requests.Session()

API_BASE = "http://localhost:5001/api"

st.set_page_config(page_title="消防大模型平台", page_icon="🔥")
st.title("🔥 消防大模型平台")

# ================= 初始化 session_state =================
if "user" not in st.session_state:
    st.session_state.user = None


# ⭐ 从 URL 参数恢复登录
if st.session_state.user is None:
    try:
        user_id = st.query_params.get("user_id", None)
        if user_id:
            resp = requests.get(f"{API_BASE}/auth/me/{user_id}", timeout=5)
            if resp.status_code == 200:
                st.session_state.user = resp.json()
                print(f"[DEBUG] 从 URL 恢复用户: {st.session_state.user}")
    except Exception as e:
        print(f"[DEBUG] URL 恢复失败: {e}")

# ================= 未登录：显示登录/注册 =================
if st.session_state.user is None:
    tab1, tab2 = st.tabs(["登录", "注册"])

    with tab1:
        with st.form("login_form"):
            username = st.text_input("用户名")
            password = st.text_input("密码", type="password")
            if st.form_submit_button("登录"):
                resp = st.session_state.http_session.post(
                    f"{API_BASE}/auth/login",
                    json={"username": username, "password": password},
                    timeout=10
                )
                if resp.status_code == 200:
                    data = resp.json()
                    st.session_state.user = data["user"]
                    # ⭐ 写入 URL 参数
                    st.query_params["user_id"] = str(data["user"]["id"])
                    st.rerun()
                else:
                    st.error("登录失败")

    with tab2:
        with st.form("register_form"):
            new_username = st.text_input("用户名", key="reg_username")
            new_password = st.text_input("密码", type="password", key="reg_password")
            if st.form_submit_button("注册"):
                try:
                    resp = st.session_state.http_session.post(
                        f"{API_BASE}/auth/register",
                        json={"username": new_username, "password": new_password, "role": "user"},
                        timeout=10
                    )
                    if resp.status_code == 200:
                        st.success("注册成功！请登录")
                    else:
                        st.error(f"注册失败：{resp.json().get('error', '未知错误')}")
                except Exception as e:
                    st.error(f"请求失败：{e}")

    st.stop()

# ================= 已登录：显示主界面 =================
user = st.session_state.user

# 侧边栏
st.sidebar.success(f"👤 {user.get('username', '未知用户')}")
if st.sidebar.button("退出登录"):
    try:
        st.session_state.http_session.post(f"{API_BASE}/auth/logout")
    except:
        pass
    st.session_state.user = None
    st.session_state.http_session = requests.Session()
    st.query_params.clear()   # ⭐ 清 URL
    st.rerun()

# 功能导航
page = st.sidebar.radio("功能导航", ["💬 智能问答", "📁 案件管理", "📄 文书管理", "🖼️ 图片识别", "🎤 语音识别", "🎬 视频识别"])

# ---------- 智能问答 ----------
if page == "💬 智能问答":
    st.header("💬 消防法规智能问答")

    query = st.text_input("请输入问题：", placeholder="例如：灭火器的维修周期是多久")
    if st.button("提问", type="primary"):
        if not query:
            st.warning("请输入问题")
        else:
            with st.spinner("正在查阅消防法规..."):
                try:
                    resp = st.session_state.http_session.post(f"{API_BASE}/rag/ask", json={"query": query}, timeout=120)
                    if resp.status_code == 200:
                        data = resp.json()
                        st.markdown("### 📋 回答")
                        st.markdown(data["answer"])
                        with st.expander("查看引用的法规依据"):
                            for i, s in enumerate(data.get("sources", [])):
                                st.write(f"**依据 {i+1}**")
                                st.info(s["content"])
                                st.caption(f"来源：{s.get('source', '未知')}")
                    else:
                        st.error(f"查询失败：{resp.json()}")
                except Exception as e:
                    st.error(f"请求失败：{e}")

# ---------- 案件管理 ----------
elif page == "📁 案件管理":
    st.header("📁 案件管理")

    # 新建案件
    with st.expander("➕ 新建案件", expanded=False):
        with st.form("new_case"):
            case_number = st.text_input("案件编号", placeholder="例如：2024-001")
            title = st.text_input("案件标题")
            description = st.text_area("案件描述")
            if st.form_submit_button("创建"):
                try:
                    import requests
                    resp = requests.post(
                        f"{API_BASE}/cases/",
                        json={
                            "case_number": case_number,
                            "title": title,
                            "description": description,
                            "user_id": st.session_state.user['id']  # ⭐ 加这行
                        },
                        timeout=10
                    )
                    if resp.status_code == 200:
                        st.toast(f"案件 {case_number} 创建成功", icon="✅")
                        st.rerun()
                    elif resp.status_code == 400:
                        st.warning(f"⚠️ {resp.json().get('error', '编号重复')}")
                    else:
                        st.error(f"失败：{resp.status_code}")
                except Exception as e:
                    st.error(f"失败：{e}")

    # 案件列表
    st.subheader("案件列表")
    try:
        user_id = st.session_state.user['id']
        resp = st.session_state.http_session.get(
            f"{API_BASE}/cases/?user_id={user_id}",
            timeout=10
        )
        if resp.status_code == 200:
            cases = resp.json()
            if cases:
                for c in cases:
                    # ⭐ 跳过空案件
                    if not c.get('case_number') or not c.get('title'):
                        continue
                    try:
                        with st.expander(f"📁 {c['case_number']} - {c['title']}"):
                            st.markdown(f"**状态**：{c['status']}")
                            st.markdown(f"**创建时间**：{c['created_at']}")

                            st.markdown("---")
                            st.markdown("**📄 生成文书**")

                            col1, col2, col3 = st.columns([3, 1, 1], gap="small")
                            with col1:
                                doc_type = st.selectbox(
                                    "选择文书类型",
                                    ["行政处罚决定书", "询问笔录", "立案审批表"],
                                    key=f"doc_type_{c['id']}"
                                )
                            with col2:
                                st.write("")
                                st.write("")
                                gen_clicked = st.button("生成", key=f"gen_{c['id']}", type="primary")
                            with col3:
                                st.write("")
                                st.write("")
                                del_clicked = st.button("删除", key=f"del_{c['id']}")

                            # ⭐ 生成文书
                            if gen_clicked:
                                with st.spinner(f"正在生成《{doc_type}》..."):
                                    try:
                                        gen_resp = st.session_state.http_session.post(
                                            f"{API_BASE}/documents/generate",
                                            json={
                                                "case_id": c['id'],
                                                "doc_type": doc_type,
                                                "case_fact": c['title'] + "。" + (c.get('description', '') or '')
                                            },
                                            timeout=300
                                        )
                                        if gen_resp.status_code == 200:
                                            result = gen_resp.json()
                                            if result.get("success"):
                                                st.success(f"✅ 生成成功：{result['filename']}")
                                                st.info("📄 请到『文书管理』页查看并下载")
                                            else:
                                                st.error(f"失败：{result.get('error')}")
                                        else:
                                            st.error(f"请求失败：{gen_resp.status_code}")
                                    except Exception as e:
                                        st.error(f"失败：{e}")

                            # ⭐ 删除案件
                            if del_clicked:
                                try:
                                    del_resp = st.session_state.http_session.delete(
                                        f"{API_BASE}/cases/{c['id']}",
                                        timeout=10
                                    )
                                    if del_resp.status_code == 200:
                                        st.toast(f"案件 {c['case_number']} 已删除", icon="🗑️")
                                        st.rerun()
                                    else:
                                        st.error(f"删除失败：{del_resp.status_code}")
                                except Exception as e:
                                    st.error(f"删除失败：{e}")

                    except Exception as e:
                        st.error(f"渲染案件 {c.get('id')} 失败：{e}")
            else:
                st.info("暂无案件")
    except Exception as e:
        st.error(f"请求失败：{e}")

# ---------- 文书管理 ----------
elif page == "📄 文书管理":
    st.header("📄 文书管理")

    try:
        user_id = st.session_state.user['id']
        resp = st.session_state.http_session.get(
            f"{API_BASE}/documents/?user_id={user_id}",
            timeout=10
        )
        if resp.status_code == 200:
            docs = resp.json()
            if docs:
                for d in docs:
                    with st.expander(f"📄 #{d['id']} - {d['doc_type']}"):
                        st.markdown(f"**关联案件 ID**：{d['case_id']}")
                        st.markdown(f"**创建时间**：{d['created_at']}")
                        st.markdown(f"**文件路径**：`{d['file_path']}`")

                        # ⭐ 直接下载（不用两级按钮）
                        import os
                        filename = os.path.basename(d['file_path'])

                        # 调后端拿文件内容
                        try:
                            dl_resp = st.session_state.http_session.get(
                                f"{API_BASE}/documents/{d['id']}/download",
                                timeout=30
                            )
                            if dl_resp.status_code == 200:
                                # ⭐ 直接下载按钮
                                st.download_button(
                                    label=f"⬇️ 下载 {filename}",
                                    data=dl_resp.content,
                                    file_name=filename,
                                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                    key=f"dl_{d['id']}"
                                )
                            else:
                                st.error("文件不存在或无法下载")
                        except Exception as e:
                            st.error(f"获取文件失败：{e}")

                        # ⭐ 删除按钮
                        if st.button(f"🗑️ 删除", key=f"del_{d['id']}"):
                            try:
                                del_resp = st.session_state.http_session.delete(
                                    f"{API_BASE}/documents/{d['id']}",
                                    timeout=10
                                )
                                if del_resp.status_code == 200:
                                    st.success("删除成功")
                                    st.rerun()
                            except Exception as e:
                                st.error(f"删除失败：{e}")
            else:
                st.info("暂无文书——请到『案件管理』生成文书")
    except Exception as e:
        st.error(f"请求失败：{e}")

# ---------- 图片识别 ----------
elif page == "🖼️ 图片识别":
    st.header("🖼️ 消防隐患图片识别")
    uploaded_file = st.file_uploader("上传消防隐患照片", type=["jpg", "jpeg", "png"])

    if uploaded_file is not None:
        st.image(uploaded_file, caption="已上传图片", width=400)

        if st.button("🔍 分析图片"):
            with st.spinner("Qwen-VL 正在分析..."):
                try:
                    import base64
                    img_b64 = base64.b64encode(uploaded_file.getbuffer()).decode("utf-8")
                    resp = st.session_state.http_session.post(f"{API_BASE}/vision/analyze", json={
                        "image_base64": img_b64,
                        "question": "这张图的消防隐患是什么？请用一句话概括。"
                    }, timeout=180)

                    if resp.status_code == 200:
                        result = resp.json()
                        st.success("分析完成")
                        st.markdown(f"**识别结果：**\n\n{result['result']}")

                        # 自动调 RAG
                        with st.spinner("检索相关法规..."):
                            rag_resp = st.session_state.http_session.post(f"{API_BASE}/rag/ask", json={
                                "query": "电动自行车停放在疏散通道，违反了什么消防法规？"
                            }, timeout=120)
                            if rag_resp.status_code == 200:
                                rag_data = rag_resp.json()
                                st.markdown("### 📋 法规依据")
                                st.markdown(rag_data["answer"])
                    else:
                        st.error(f"分析失败：{resp.text}")
                except Exception as e:
                    st.error(f"请求失败：{e}")

# ---------- 语音识别 ----------
elif page == "🎤 语音识别":
    st.header("🎤 语音识别")
    st.info("使用麦克风录音，系统自动转成文字并检索法规")

    try:
        from audiorecorder import audiorecorder

        audio = audiorecorder("点击开始录音", "点击停止录音")

        if len(audio) > 0:
            st.success("录音完成！")
            st.audio(audio.export().read())

            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                audio.export(tmp.name, format="wav")
                tmp_path = tmp.name

            if st.button("🔍 识别并检索"):
                with st.spinner("Whisper 识别中..."):
                    with open(tmp_path, "rb") as f:
                        files = {"audio": ("recording.wav", f, "audio/wav")}
                        resp = st.session_state.http_session.post(
                            f"{API_BASE}/voice/transcribe",
                            files=files,
                            timeout=300
                        )

                    if resp.status_code == 200:
                        data = resp.json()
                        recognized_text = data.get("text", "")
                        st.markdown(f"**识别结果：** {recognized_text}")

                        # ⭐ 自动调 RAG
                        with st.spinner("检索法规..."):
                            rag_resp = st.session_state.http_session.post(
                                f"{API_BASE}/rag/ask",
                                json={"query": recognized_text},
                                timeout=120
                            )
                            if rag_resp.status_code == 200:
                                rag_data = rag_resp.json()
                                st.markdown("### 📋 法规依据")
                                st.markdown(rag_data["answer"])
                                with st.expander("查看引用的法规依据"):
                                    for i, s in enumerate(rag_data.get("sources", [])):
                                        st.write(f"**依据 {i + 1}**")
                                        st.info(s["content"])
                    else:
                        st.error(f"识别失败：{resp.text}")
    except ImportError:
        st.warning("请先安装：pip install streamlit-audiorecorder")


# ---------- 视频识别 ----------
elif page == "🎬 视频识别":
    st.header("🎬 视频识别")

    uploaded_video = st.file_uploader("上传视频（<30 秒）", type=["mp4", "mov", "avi"])

    if uploaded_video is not None:
        st.video(uploaded_video)

        frame_interval = st.slider("抽帧间隔（帧）", 10, 90, 30)

        if st.button("🔍 分析视频", type="primary"):
            with st.spinner("视频分析中（可能需 1-2 分钟）..."):
                files = {"video": (uploaded_video.name, uploaded_video.getvalue(), "video/mp4")}
                data = {"frame_interval": str(frame_interval)}

                resp = st.session_state.http_session.post(
                    f"{API_BASE}/video/analyze",
                    files=files,
                    data=data,
                    timeout=1800
                )

                if resp.status_code == 200:
                    result = resp.json()
                    if result.get("success"):
                        st.success(f"分析完成：共 {result['total_frames']} 帧，{result['hazard_frames']} 帧有隐患")

                        # 展示隐患帧
                        for item in result["results"]:
                            if "无隐患" not in item["result"]:
                                with st.expander(f"⚠️ 第 {item['frame']} 帧"):
                                    st.markdown(item["result"])

                        if result.get("hazard_frames", 0) > 0:
                            st.markdown("---")
                            st.markdown("### 📋 法规依据")  # ⭐ 直接显示，不用按钮

                            # ⭐ 自动调 RAG
                            with st.spinner("正在检索法规..."):
                                q = "电动自行车停放在楼梯间，占用疏散通道，违反了什么消防法规？"
                                rag_resp = st.session_state.http_session.post(
                                    f"{API_BASE}/rag/ask",
                                    json={"query": q},
                                    timeout=120
                                )
                                if rag_resp.status_code == 200:
                                    rag_data = rag_resp.json()
                                    st.markdown(rag_data["answer"])
                                    with st.expander("查看引用的法规依据"):
                                        for i, s in enumerate(rag_data.get("sources", [])):
                                            st.write(f"**依据 {i + 1}**")
                                            st.info(s["content"])
                                            st.caption(f"来源：{s.get('source', '未知')}")
                                else:
                                    st.error(f"检索失败")
                    else:
                        st.error(f"分析失败：{result.get('error')}")
                else:
                    st.error(f"请求失败：{resp.text}")