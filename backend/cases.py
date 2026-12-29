from flask import Blueprint, request, jsonify
from models import db, Case

cases_bp = Blueprint('cases', __name__)


@cases_bp.route('/', methods=['GET'])
def list_cases():
    # ⭐ 按 user_id 过滤
    user_id = request.args.get('user_id', type=int)
    if user_id:
        cases = Case.query.filter_by(created_by=user_id).all()
    else:
        cases = Case.query.all()

    return jsonify([{
        "id": c.id,
        "case_number": c.case_number,
        "title": c.title,
        "status": c.status,
        "created_at": str(c.created_at)
    } for c in cases])


@cases_bp.route('/', methods=['POST'])
def create_case():
    data = request.json

    # ⭐ 检查编号是否重复（按 user_id 隔离）
    user_id = data.get('user_id', 1)
    existing = Case.query.filter_by(
        case_number=data['case_number'],
        created_by=user_id
    ).first()
    if existing:
        return jsonify({
            "success": False,
            "error": f"案件编号 {data['case_number']} 已存在"
        }), 400

    case = Case(
        case_number=data['case_number'],
        title=data['title'],
        description=data.get('description', ''),
        created_by=user_id    # ⭐ 用前端的 user_id
    )
    db.session.add(case)
    db.session.commit()
    return jsonify({"message": "创建成功", "case_id": case.id})


@cases_bp.route('/<int:case_id>', methods=['GET'])
def get_case(case_id):
    case = Case.query.get_or_404(case_id)
    return jsonify({
        "id": case.id,
        "case_number": case.case_number,
        "title": case.title,
        "description": case.description,
        "status": case.status,
        "created_at": str(case.created_at)
    })


@cases_bp.route('/<int:case_id>', methods=['DELETE'])
def delete_case(case_id):
    case = Case.query.get_or_404(case_id)
    db.session.delete(case)
    db.session.commit()
    return jsonify({"message": "删除成功"})