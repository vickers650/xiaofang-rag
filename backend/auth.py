from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.json
    if User.query.filter_by(username=data['username']).first():
        return jsonify({"error": "用户已存在"}), 400

    user = User(
        username=data['username'],
        password_hash=generate_password_hash(data['password']),
        role=data.get('role', 'user')
    )
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "注册成功", "user_id": user.id})


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(username=data['username']).first()
    if not user or not check_password_hash(user.password_hash, data['password']):
        return jsonify({"error": "用户名或密码错误"}), 401

    login_user(user)
    return jsonify({
        "message": "登录成功",
        "user": {"id": user.id, "username": user.username, "role": user.role}
    })


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "已退出"})


@auth_bp.route('/me', methods=['GET'])
@login_required
def me():
    return jsonify({
        "id": current_user.id,
        "username": current_user.username,
        "role": current_user.role
    })


@auth_bp.route('/me/<int:user_id>', methods=['GET'])
def me_by_id(user_id):
    user = User.query.get(user_id)
    if user:
        return jsonify({
            "id": user.id,
            "username": user.username,
            "role": user.role
        })
    return jsonify({"error": "用户不存在"}), 404