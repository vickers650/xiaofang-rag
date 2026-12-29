from flask import Blueprint, request, jsonify
import sys
import os

# ⭐ 把上级目录加入 path，让 backend 能找到 rag_engine
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag_engine import FireRAGEngine

rag_bp = Blueprint('rag', __name__)

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = FireRAGEngine()
    return _engine


@rag_bp.route('/ask', methods=['POST'])
def ask():
    data = request.json
    query = data.get('query', '')
    if not query:
        return jsonify({"error": "缺少 query"}), 400

    try:
        engine = get_engine()
        answer, sources = engine.ask(query)
        return jsonify({
            "query": query,
            "answer": answer,
            "sources": [{
                "content": d.page_content,
                "source": d.metadata.get("source", "")
            } for d in sources]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500