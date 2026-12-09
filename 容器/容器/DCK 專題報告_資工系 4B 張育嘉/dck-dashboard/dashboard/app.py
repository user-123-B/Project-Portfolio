"""DCK 堆疊監控儀表板（Flask）
  GET /             儀表板頁面（每 5 秒自動更新）
  GET /api/status   JSON 狀態
  GET /healthz      給 Docker／Kubernetes 的健康檢查
"""
from flask import Flask, jsonify, render_template

from monitor import collect

app = Flask(__name__)
app.json.ensure_ascii = False


@app.get("/")
def index():
    return render_template("index.html", s=collect())


@app.get("/api/status")
def status():
    return jsonify(collect())


@app.get("/healthz")
def healthz():
    return {"ok": True}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
