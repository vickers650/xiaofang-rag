from flask import Blueprint, request, jsonify
import whisper
import os
import tempfile

voice_bp = Blueprint('voice', __name__)

# 缓存 Whisper 模型
_whisper_model = None

def get_whisper():
    global _whisper_model
    if _whisper_model is None:
        _whisper_model = whisper.load_model("medium")   # ⭐ medium 更准
    return _whisper_model


@voice_bp.route('/transcribe', methods=['POST'])
def transcribe():
    """接收音频文件，转成文字"""
    if 'audio' not in request.files:
        return jsonify({"error": "缺少音频文件"}), 400

    audio_file = request.files['audio']

    # 保存临时文件
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        audio_file.save(tmp.name)
        tmp_path = tmp.name

    try:
        model = get_whisper()
        result = model.transcribe(tmp_path, language="zh")
        text = result["text"].strip()

        # 删除临时文件
        os.unlink(tmp_path)

        return jsonify({
            "success": True,
            "text": text
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500