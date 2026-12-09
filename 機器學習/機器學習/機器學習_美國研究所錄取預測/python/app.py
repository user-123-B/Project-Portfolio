"""美國研究所錄取預測｜Streamlit 互動介面
執行：streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from admitml import core

st.set_page_config(page_title="研究所錄取預測", page_icon="🎓", layout="wide")
st.title("🎓 美國研究所錄取預測")
st.caption("張育嘉 B2202803｜機器學習課程作品｜scikit-learn：Logistic Regression、Decision Tree、Random Forest、SVM")


@st.cache_data
def data():
    return core.load()


@st.cache_resource
def train(fs):
    return core.evaluate(data(), core.FEATURE_SETS[fs])


df = data()
fs = st.sidebar.radio("特徵組", list(core.FEATURE_SETS), index=1)
feats = core.FEATURE_SETS[fs]
res, models, (Xte, yte) = train(fs)
st.sidebar.markdown(f"**資料**：{len(df)} 筆，錄取 {df[core.TARGET].mean():.0%}  \n**切分**：80% 訓練／20% 測試（random_state=42）  \n"
                    f"**驗證**：分層 5 折交叉驗證")

t1, t2, t3, t4 = st.tabs(["🔮 錄取預測", "📊 模型比較", "🔍 資料探索", "🧭 特徵重要性"])

with t1:
    st.subheader("輸入申請者條件")
    c = st.columns(len(feats))
    rng = {"GRE Score": (290, 340, 321, 1), "TOEFL Score": (92, 120, 109, 1), "University Rating": (1, 5, 4, 1),
           "SOP": (1.0, 5.0, 4.0, 0.5), "LOR": (1.0, 5.0, 4.0, 0.5), "CGPA": (6.8, 9.92, 8.68, 0.01), "Research": (0, 1, 1, 1)}
    app = {}
    for col, f in zip(c, feats):
        lo, hi, dv, step = rng[f]
        app[f] = col.number_input(core.ZH[f], lo, hi, dv, step)
    probs = core.predict(models, app, feats)
    m = st.columns(4)
    for col, (n, p) in zip(m, probs.items()):
        col.metric(n, f"{p:.1%}", "錄取" if p >= 0.5 else "-未錄取")
    best = res.sort_values("Accuracy", ascending=False).iloc[0]["演算法"]
    fig = go.Figure(go.Indicator(mode="gauge+number", value=probs[best] * 100, number={"suffix": "%"},
                                 title={"text": f"最佳模型 {best} 的錄取機率"},
                                 gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#2563eb"},
                                        "steps": [{"range": [0, 50], "color": "#fee2e2"}, {"range": [50, 100], "color": "#dcfce7"}],
                                        "threshold": {"line": {"color": "#111", "width": 3}, "value": 50}}))
    fig.update_layout(height=280, margin=dict(t=60, b=10))
    st.plotly_chart(fig, use_container_width=True)
    # 申請者在資料中的位置
    x, y = ("GRE Score", "CGPA")
    sc = px.scatter(df, x=x, y=y, color=df[core.TARGET].map({0: "未錄取", 1: "錄取"}), opacity=0.55,
                    color_discrete_map={"未錄取": "#94a3b8", "錄取": "#2563eb"}, labels={"color": ""})
    sc.add_trace(go.Scatter(x=[app.get(x, 321)], y=[app.get(y, 8.68)], mode="markers", name="這位申請者",
                            marker=dict(symbol="star", size=22, color="#f59e0b", line=dict(color="#111", width=1))))
    sc.update_layout(height=380, title="這位申請者在 400 筆資料中的位置（GRE × CGPA）")
    st.plotly_chart(sc, use_container_width=True)
    st.caption("Decision Tree 只會輸出 0% 或 100%（葉節點純度），Random Forest 是多棵樹投票的比例；Logistic Regression 與 SVM 的機率較平滑。")

with t2:
    st.subheader(f"{fs}：測試集表現與 5 折交叉驗證")
    st.dataframe(res.set_index("演算法").style.format("{:.4f}").highlight_max(axis=0, color="#dcfce7"), use_container_width=True)
    a, b = st.columns(2)
    long = res.melt(id_vars="演算法", value_vars=["Accuracy", "5 折 CV 平均"], var_name="指標", value_name="值")
    a.plotly_chart(px.bar(long, x="演算法", y="值", color="指標", barmode="group", range_y=[0.7, 1], text_auto=".3f",
                          title="測試集 vs 交叉驗證"), use_container_width=True)
    roc = go.Figure()
    for n, mdl in models.items():
        fpr, tpr = core.roc(mdl, Xte, yte)
        roc.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines", name=f"{n}（{res.set_index('演算法').loc[n, 'AUC']:.3f}）"))
    roc.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(dash="dash", color="#9ca3af"), showlegend=False))
    roc.update_layout(title="ROC 曲線（括號內為 AUC）", xaxis_title="偽陽性率", yaxis_title="真陽性率")
    b.plotly_chart(roc, use_container_width=True)
    pick = st.selectbox("混淆矩陣", list(models))
    cm = core.confusion(models[pick], Xte, yte)
    st.plotly_chart(px.imshow(cm, text_auto=True, x=["預測未錄取", "預測錄取"], y=["實際未錄取", "實際錄取"],
                              color_continuous_scale="Blues").update_layout(height=320), use_container_width=False)
    st.info("SVM 測試集準確率最高；Logistic Regression 交叉驗證平均最高，兩者差距在一個標準差內。"
            "Decision Tree 未剪枝，把多位未錄取者誤判為錄取（Recall 高、Precision 低），屬於過度擬合。")

with t3:
    a, b = st.columns(2)
    corr = df[list(core.ZH) + ["Chance of Admit"]].corr()
    a.plotly_chart(px.imshow(corr.round(2), text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                             title="相關係數").update_layout(height=480), use_container_width=True)
    f = b.selectbox("特徵分布", list(core.ZH), index=5, format_func=lambda k: core.ZH[k])
    b.plotly_chart(px.histogram(df, x=f, color=df[core.TARGET].map({0: "未錄取", 1: "錄取"}), barmode="overlay", nbins=30,
                                color_discrete_map={"未錄取": "#94a3b8", "錄取": "#2563eb"}, labels={"color": ""}).update_layout(height=480),
                   use_container_width=True)
    st.caption("CGPA、GRE、TOEFL 與錄取機率的相關係數都超過 0.8，彼此之間也高度相關，所以只用 4 個特徵的模型二並沒有比較差。")

with t4:
    pick = st.selectbox("模型", list(models), index=3, key="imp")
    imp = core.importance(models[pick], Xte, yte)
    st.plotly_chart(px.bar(x=imp.values, y=[core.ZH[i] for i in imp.index], orientation="h", labels={"x": "打亂該特徵後準確率下降", "y": ""},
                           title=f"{pick} 的排列重要性（重複 20 次平均）").update_yaxes(autorange="reversed"), use_container_width=True)
    st.caption("排列重要性不依賴模型內部結構，可以公平比較四種模型；數值越大代表模型越依賴該特徵。")
