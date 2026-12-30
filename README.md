cat > README.md << 'EOF'
# 消防法规智能问答与执法辅助平台

基于 RAG + 多模态的消防法规问答、隐患识别与执法文书生成平台。

## 核心功能
- 消防法规 RAG 问答：FAISS + bge-m3 + DeepSeek-V3，回答带法条来源引用
- 图片/视频消防隐患识别：Qwen-VL；视频抽帧 + YOLOv8n 预筛降本
- 语音识别检索：Whisper 中文转写
- 用户登录、案件管理、执法文书生成与下载（行政处罚决定书 / 询问笔录 / 立案审批表）

## 技术栈
- 后端：Flask、Flask-Login、SQLAlchemy(SQLite)
- 前端：Streamlit
- RAG：LangChain、FAISS、BAAI/bge-m3、DeepSeek-V3
- 多模态：Qwen3-VL、Whisper、OpenCV、YOLOv8
- 文书生成：python-docx

## 目录结构
- `backend/`：Flask API 与业务模块
- `frontend/`：Streamlit 前端页面
- `rag_engine.py`：RAG 检索引擎
- `vector_store/`：FAISS 向量库与文本块
- `output/`：生成的 Word 文书

## 环境变量配置
复制 `.env.example` 为 `.env`，填入你的硅基流动 API Key：

SILICONFLOW_API_KEY=你的密钥
LLM_BASE_URL=https://api.siliconflow.cn/v1
EMBEDDING_MODEL_NAME=BAAI/bge-m3
LLM_MODEL_NAME=deepseek-ai/DeepSeek-V3

## 启动方式
1. 启动后端：
cd backend
python app.py

2. 启动前端（另开一个终端）：
cd frontend
python -m streamlit run app.py --server.port 8501 --server.address 0.0.0.0