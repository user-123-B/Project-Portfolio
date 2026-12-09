"""低光影像增強｜Streamlit 互動介面（直接呼叫 enhance.py 的四種方法與指標）
執行：streamlit run app.py
"""
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

import enhance

st.set_page_config(page_title="低光影像增強", page_icon="🌗", layout="wide")
st.title("🌗 低光影像增強：HSV 直方圖等化 × CLAHE")
st.caption("張育嘉 B2202803｜影像處理｜Python + OpenCV｜所有運算在本機完成")

with st.sidebar:
    up = st.file_uploader("上傳照片（JPG/PNG）", type=["jpg", "jpeg", "png"])
    st.markdown("**CLAHE 參數**")
    clip = st.slider("clipLimit（對比放大上限）", 0.5, 8.0, 2.0, 0.5)
    tiles = st.slider("tileGridSize（區塊數）", 2, 16, 8, 1)
    maxw = st.select_slider("處理寬度", [480, 800, 1200], 800)

if up is not None:
    bgr = cv2.imdecode(np.frombuffer(up.read(), np.uint8), cv2.IMREAD_COLOR)
else:
    bgr = cv2.imread(str(Path(__file__).parent / "images" / "cave_original.jpg"))
if bgr.shape[1] > maxw:
    bgr = cv2.resize(bgr, (maxw, int(bgr.shape[0] * maxw / bgr.shape[1])), interpolation=cv2.INTER_AREA)

res = {"原圖": bgr, "RGB 三通道等化": enhance.rgb_equalize(bgr), "HSV-V 全域等化": enhance.hsv_v_equalize(bgr),
       f"HSV-V CLAHE（{clip:g}, {tiles}×{tiles}）": enhance.hsv_v_clahe(bgr, clip, tiles)}
rgb = {k: cv2.cvtColor(v, cv2.COLOR_BGR2RGB) for k, v in res.items()}

t1, t2, t3 = st.tabs(["🖼️ 四種方法比較", "📈 V 通道直方圖", "🔎 滑桿對照"])
with t1:
    cols = st.columns(4)
    for c, (k, im) in zip(cols, rgb.items()):
        c.image(im, caption=k, use_container_width=True)
    df = pd.DataFrame({k: enhance.metrics(bgr, v) for k, v in res.items()}).T
    best = {"過曝比例 V>250 (%)": "min", "亮度熵 (bits)": "max", "色相平均偏移 (度)": "min"}
    sty = df.style.format("{:.2f}")
    for col, how in best.items():
        sty = sty.highlight_min(subset=pd.IndexSlice[df.index[1:], [col]], color="#dcfce7", props="font-weight:bold") if how == "min" else \
              sty.highlight_max(subset=pd.IndexSlice[df.index[1:], [col]], color="#dcfce7", props="font-weight:bold")
    st.dataframe(sty, use_container_width=True)
    st.caption("綠底為三種增強方法中最佳者。色相偏移只計算原圖飽和度 > 40 的像素。RGB 三通道等化亮度和 HSV-V 差不多，但色相偏移大很多；CLAHE 過曝最少、亮度熵最高。")

with t2:
    fig = make_subplots(rows=1, cols=4, subplot_titles=list(res), shared_yaxes=True)
    for i, (k, im) in enumerate(res.items(), 1):
        v = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)[:, :, 2]
        h = np.bincount(v.ravel(), minlength=256) / v.size
        fig.add_trace(go.Bar(x=np.arange(256), y=h / h.max(), marker_color="#64748b", showlegend=False), row=1, col=i)
        fig.add_trace(go.Scatter(x=np.arange(256), y=h.cumsum(), line=dict(color="#dc2626"), showlegend=False),
                      row=1, col=i)
    fig.update_layout(height=380, bargap=0, margin=dict(t=40))
    fig.update_yaxes(range=[0, 1.02])
    st.plotly_chart(fig, use_container_width=True)
    st.caption("灰柱為 V 值直方圖（以最高柱正規化），紅線為累積分布（CDF）。全域等化把 CDF 拉成直線，直方圖出現梳齒空隙；CLAHE 只做局部拉伸。")

with t3:
    a = st.selectbox("左", list(rgb), 0)
    b = st.selectbox("右", list(rgb), 3)
    pos = st.slider("分隔位置 (%)", 0, 100, 50)
    x = int(bgr.shape[1] * pos / 100)
    comb = np.concatenate([rgb[a][:, :x], rgb[b][:, x:]], axis=1).copy()
    if 0 < x < comb.shape[1]:
        comb[:, max(0, x - 1):x + 1] = (255, 255, 0)
    st.image(comb, caption=f"左：{a}｜右：{b}", use_container_width=True)
