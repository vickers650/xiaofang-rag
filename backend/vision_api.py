from flask import Blueprint, request, jsonify
import base64
import os
import requests

vision_bp = Blueprint('vision', __name__)

SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY")


@vision_bp.route('/analyze', methods=['POST'])
def analyze_image():
    """分析图片，识别消防隐患"""
    data = request.json
    image_b64 = data.get('image_base64', '')
    question = data.get('question', '这张图的消防隐患是什么？请用一句话概括。')

    if not image_b64:
        return jsonify({"error": "缺少 image_base64"}), 400

    try:
        url = "https://api.siliconflow.cn/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {SILICONFLOW_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "Qwen/Qwen3-VL-8B-Instruct",
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": question},
                    {"type": "image_url",
                     "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}
                ]
            }]
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=180)
        result = resp.json()

        if "choices" in result:
            return jsonify({
                "success": True,
                "result": result["choices"][0]["message"]["content"]
            })
        else:
            return jsonify({"success": False, "error": str(result)}), 500

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@vision_bp.route('/upload', methods=['POST'])
def upload_image():
    if 'image' not in request.files:
        return jsonify({"error": "缺少图片"}), 400

    image_file = request.files['image']
    import base64
    img_b64 = base64.b64encode(image_file.read()).decode('utf-8')

    url = "https://api.siliconflow.cn/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {SILICONFLOW_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "Qwen/Qwen3-VL-8B-Instruct",
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": "这张图的消防隐患是什么？请用一句话概括。"},
                {"type": "image_url",
                 "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
            ]
        }]
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=180)
    result = resp.json()
    if "choices" in result:
        return jsonify({"success": True, "result": result["choices"][0]["message"]["content"]})
    return jsonify({"success": False, "error": str(result)}), 500