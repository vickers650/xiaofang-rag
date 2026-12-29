import os
from dotenv import load_dotenv

# ⭐ 加载根目录的 .env
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_root, ".env"))

from flask import Flask, jsonify
from flask_cors import CORS
from flask_login import LoginManager
from models import db, User
from auth import auth_bp
from cases import cases_bp
from documents import documents_bp
from rag_api import rag_bp
from vision_api import vision_bp
from voice_api import voice_bp      # ⭐ 新增
from video_api import video_bp      # ⭐ 新增

app = Flask(__name__)
app.config['SECRET_KEY'] = 'fire-rag-platform-secret-key-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
CORS(app,
     resources={r"/api/*": {"origins": "*"}},
     supports_credentials=True,
     allow_headers=["Content-Type", "Authorization"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

login_manager = LoginManager()
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(cases_bp, url_prefix='/api/cases')
app.register_blueprint(documents_bp, url_prefix='/api/documents')
app.register_blueprint(rag_bp, url_prefix='/api/rag')
app.register_blueprint(vision_bp, url_prefix='/api/vision')
app.register_blueprint(voice_bp, url_prefix='/api/voice')    # ⭐ 新增
app.register_blueprint(video_bp, url_prefix='/api/video')    # ⭐ 新增

@app.route('/')
def index():
    return jsonify({"message": "消防大模型平台 API", "status": "running"})


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("✅ 数据库初始化完成")
    print("🚀 后端启动：http://localhost:5001")
    app.run(debug=True, host='0.0.0.0', port=5001)