from flask import Blueprint, request, jsonify, send_file
from models import db, Document, Case    # ⭐ 加 Case
import os
from datetime import datetime
from doc_generator import (
    generate_decision_doc,
    generate_record_doc,
    generate_table_doc
)

documents_bp = Blueprint('documents', __name__)

# ⭐ 输出目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


@documents_bp.route('/', methods=['GET'])
def list_documents():
    # ⭐ 按 user_id 过滤（通过 Case 关联）
    user_id = request.args.get('user_id', type=int)
    if user_id:
        # 找该用户的所有案件
        user_cases = Case.query.filter_by(created_by=user_id).all()
        case_ids = [c.id for c in user_cases]
        if case_ids:
            docs = Document.query.filter(Document.case_id.in_(case_ids)).all()
        else:
            docs = []
    else:
        docs = Document.query.all()

    return jsonify([{
        "id": d.id,
        "case_id": d.case_id,
        "doc_type": d.doc_type,
        "file_path": d.file_path,
        "created_at": str(d.created_at)
    } for d in docs])


@documents_bp.route('/generate', methods=['POST'])
def generate_document():
    """⭐ 根据案件生成文书并自动登记"""
    data = request.json
    case_id = data.get('case_id')
    doc_type = data.get('doc_type', '行政处罚决定书')
    case_fact = data.get('case_fact', '')

    if not case_fact:
        return jsonify({"error": "缺少案件事实"}), 400

    try:
        # 1. 根据类型生成 Word
        if doc_type == "行政处罚决定书":
            doc = generate_decision_doc(case_fact)
        elif doc_type == "询问笔录":
            doc = generate_record_doc(case_fact)
        elif doc_type == "立案审批表":
            doc = generate_table_doc(case_fact)
        else:
            return jsonify({"error": f"不支持的文书类型：{doc_type}"}), 400

        # 2. 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{doc_type}_{case_id}_{timestamp}.docx"
        file_path = os.path.join(OUTPUT_DIR, filename)
        doc.save(file_path)

        # 3. ⭐ 自动登记到数据库
        record = Document(
            case_id=case_id,
            doc_type=doc_type,
            file_path=file_path,
            content=case_fact
        )
        db.session.add(record)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "文书生成并登记成功",
            "doc_id": record.id,
            "file_path": file_path,
            "filename": filename
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@documents_bp.route('/<int:doc_id>/download', methods=['GET'])
def download_document(doc_id):
    doc = Document.query.get_or_404(doc_id)
    if not doc.file_path or not os.path.exists(doc.file_path):
        return jsonify({"error": "文件不存在"}), 404
    return send_file(doc.file_path, as_attachment=True)


@documents_bp.route('/<int:doc_id>', methods=['DELETE'])
def delete_document(doc_id):
    doc = Document.query.get_or_404(doc_id)
    # 删除文件
    if doc.file_path and os.path.exists(doc.file_path):
        os.remove(doc.file_path)
    db.session.delete(doc)
    db.session.commit()
    return jsonify({"message": "删除成功"})