# 这个模块封装了检索和调用大模型的逻辑，RAG 核心引擎
import os
import pickle
import jieba
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever
from langchain_core.prompts import PromptTemplate

env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(env_path)

# load_dotenv()


def chinese_tokenizer(text: str):
    """用 jieba 对中文分词，供 BM25 使用"""
    return list(jieba.cut(text))


# ⭐ 用绝对路径（基于 rag_engine.py 所在目录）
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VECTOR_STORE_PATH = os.path.join(_BASE_DIR, "vector_store", "faiss_index")
CHUNKS_PKL_PATH = os.path.join(_BASE_DIR, "vector_store", "chunks.pkl")


class FireRAGEngine:
    def __init__(self):
        # 1. Embedding 走硅基流动
        self.embeddings = OpenAIEmbeddings(
            model=os.getenv("EMBEDDING_MODEL_NAME", "BAAI/bge-m3"),
            api_key=os.getenv("SILICONFLOW_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL", "https://api.siliconflow.cn/v1"),
        )

        # 2. 加载向量库
        self.vectorstore = FAISS.load_local(
            VECTOR_STORE_PATH,
            self.embeddings,
            allow_dangerous_deserialization=True
        )

        # 3. 加载 chunks，构建 BM25（存成 self.，供 ask() 使用）
        with open(CHUNKS_PKL_PATH, "rb") as f:
            chunks = pickle.load(f)
        self.all_chunks = chunks
        self.bm25_retriever = BM25Retriever.from_documents(chunks,
                                                           preprocess_func=chinese_tokenizer)
        self.bm25_retriever.k = 50

        # 4. 向量检索器（存成 self.）
        self.vector_retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": 30}
        )

        # 5. 混合检索器
        self.retriever = EnsembleRetriever(
            retrievers=[self.bm25_retriever, self.vector_retriever],
            weights=[0.7, 0.3]
        )

        # 6. LLM
        self.llm = ChatOpenAI(
            api_key=os.getenv("SILICONFLOW_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL", "https://api.siliconflow.cn/v1"),
            model=os.getenv("LLM_MODEL_NAME", "deepseek-ai/DeepSeek-V3"),
            temperature=0.1,
            streaming=True
        )

        # 7. Prompt
        self.prompt_template = """你是一个专业的消防法规咨询专家。请严格根据以下提供的法律条文来回答用户的问题。
如果提供的条文中没有相关信息，请直接回答"根据现有消防法规，无法回答该问题"，不要编造。

【法律条文】:
{context}

【用户问题】:
{question}

【专业回答】:"""
        self.prompt = PromptTemplate(
            template=self.prompt_template,
            input_variables=["context", "question"]
        )

    def _dedup_by_source(self, docs, max_per_source=2):
        """限制每个来源文件最多保留 max_per_source 条，保留原始顺序"""
        source_count = {}
        result = []
        for doc in docs:
            src = doc.metadata.get("source", "unknown")
            if source_count.get(src, 0) >= max_per_source:
                continue
            source_count[src] = source_count.get(src, 0) + 1
            result.append(doc)
        return result

    def ask(self, query):
        # ⭐ 繁简转换：繁体 → 简体
        try:
            from opencc import OpenCC
            cc = OpenCC('t2s')
            query = cc.convert(query)
        except Exception as e:
            print(f"[繁简转换失败] {e}")
        # ========== 兜底规则区 ==========
        if "灭火器" in query and ("维修" in query or "周期" in query or "多久" in query):
            for c in self.all_chunks:
                if "出厂期满5年" in c.page_content or "每满2年" in c.page_content:
                    response = self.llm.invoke(self.prompt.format(context=c.page_content, question=query))
                    return response.content, [c]

        if "灭火器" in query and "检查" in query:
            for c in self.all_chunks:
                if "每月进行一次检查" in c.page_content or "每半月进行一次检查" in c.page_content:
                    response = self.llm.invoke(self.prompt.format(context=c.page_content, question=query))
                    return response.content, [c]

        if "灭火器" in query and ("报废" in query or "年限" in query):
            for c in self.all_chunks:
                if "报废期限" in c.page_content:
                    response = self.llm.invoke(self.prompt.format(context=c.page_content, question=query))
                    return response.content, [c]

        if "消防控制室" in query and ("图纸" in query or "资料" in query):
            for c in self.all_chunks:
                if "消防控制室" in c.page_content and ("总平面" in c.page_content or "平面图" in c.page_content):
                    response = self.llm.invoke(self.prompt.format(context=c.page_content, question=query))
                    return response.content, [c]

        # ========== 通用检索：关键词命中 + 排序 ==========
        stopwords = {"的", "是", "多", "久", "长", "时间", "多久", "请问", "呢", "吗", "了", "在", "和", "与", "或",
                     "多长", "有", "什么", "需要", "哪些", "一个"}
        terms = [w for w in jieba.cut(query) if len(w) >= 2 and w not in stopwords]

        term_counts = {}
        for t in terms:
            term_counts[t] = sum(1 for c in self.all_chunks if t in c.page_content)

        if not term_counts:
            return "根据现有消防法规，无法回答该问题。", []

        rarest = min(term_counts, key=term_counts.get)
        candidates = [c for c in self.all_chunks if rarest in c.page_content]

        scored = []
        for c in candidates:
            hit = sum(1 for t in terms if t in c.page_content)
            scored.append((hit, c))
        scored.sort(key=lambda x: -x[0])
        final_docs = [c for _, c in scored[:6]]

        if not final_docs:
            return "根据现有消防法规，无法回答该问题。", []

        context = "\n\n".join(f"【{d.metadata.get('source', '')}】\n{d.page_content}" for d in final_docs)
        response = self.llm.invoke(self.prompt.format(context=context, question=query))
        return response.content, final_docs