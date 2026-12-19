from flask import Flask, request, jsonify
import subprocess
import os

app = Flask(__name__)

# ====================== 配置区 自行修改 ======================
# 所有脚本存放根目录（Windows路径）
SCRIPT_ROOT = r"Y:\n8ndata\n8n-scripts"
# Python解释器路径，执行where python找到
PYTHON_EXE = r"Y:\Python\Python313\python.exe"
# ==========================================================

@app.route("/run", methods=["POST"])
def run_script():
    req = request.get_json()
    if not req:
        return jsonify({"error": "需要JSON参数"}), 400

    # 必填：脚本文件名，例如 test.py
    script_name = req.get("script_name")
    # 可选：传入脚本参数，数组形式 ["arg1","arg2"]
    args = req.get("args", [])

    if not script_name:
        return jsonify({"error": "缺少 script_name 参数"}), 400

    # 拼接完整脚本路径（防止路径穿越攻击）
    script_path = os.path.abspath(os.path.join(SCRIPT_ROOT, script_name))
    if not script_path.startswith(os.path.abspath(SCRIPT_ROOT)):
        return jsonify({"error": "禁止访问脚本目录外文件"}), 403
    if not os.path.exists(script_path):
        return jsonify({"error": f"脚本不存在: {script_path}"}), 404

    # 构造执行命令
    cmd = [PYTHON_EXE, script_path] + args
    try:
        result = subprocess.run(
                    cmd,
                    capture_output=True,
                    encoding="utf-8",
                    timeout=300,
                    errors="replace"
                )
    except subprocess.TimeoutExpired:
        return jsonify({"error": "脚本执行超时"}), 504

    return jsonify({
        "success": True,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "returncode": result.returncode
    })

if __name__ == "__main__":
    # 必须0.0.0.0，否则docker容器无法连接
    app.run(host="0.0.0.0", port=8123, debug=False)
