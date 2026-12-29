from flask import Blueprint, request, jsonify
import os
import cv2
import base64
import requests
import tempfile

video_bp = Blueprint('video', __name__)

SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY")


@video_bp.route('/analyze', methods=['POST'])
def analyze_video():
    """接收视频，抽帧 + 逐帧 Qwen-VL 识别"""
    if 'video' not in request.files:
        return jsonify({"error": "缺少视频文件"}), 400

    video_file = request.files['video']
    frame_interval = int(request.form.get('frame_interval', 30))

    # 保存临时视频
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
        video_file.save(tmp.name)
        tmp_path = tmp.name

    try:
        # 抽帧
        frames_dir = tempfile.mkdtemp()
        cap = cv2.VideoCapture(tmp_path)
        count, saved = 0, 0
        frame_files = []
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if count % frame_interval == 0:
                fp = os.path.join(frames_dir, f"frame_{saved:04d}.jpg")
                cv2.imwrite(fp, frame)
                frame_files.append(fp)
                saved += 1
            count += 1
        cap.release()

        # 逐帧分析
        results = []
        for i, fp in enumerate(frame_files):
            with open(fp, "rb") as f:
                img_b64 = base64.b64encode(f.read()).decode("utf-8")

            url = "https://api.siliconflow.cn/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {SILICONFLOW_API_KEY}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "Qwen/Qwen3-VL-8B-Instruct",
                "messages": [{"role": "user", "content": [
                    {"type": "text", "text": "这帧画面有什么消防隐患？如果没有，回答'无隐患'。"},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
                ]}]
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=180)
            result = resp.json()
            if "choices" in result:
                content = result["choices"][0]["message"]["content"]
                results.append({"frame": i + 1, "result": content})

        # 清理
        os.unlink(tmp_path)
        for f in os.listdir(frames_dir):
            os.remove(os.path.join(frames_dir, f))
        os.rmdir(frames_dir)

        # 统计有隐患的帧
        hazard_frames = [r for r in results if "无隐患" not in r["result"]]

        return jsonify({
            "success": True,
            "total_frames": len(results),
            "hazard_frames": len(hazard_frames),
            "results": results
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500