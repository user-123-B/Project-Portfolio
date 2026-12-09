"""深度學習互動實驗室（Streamlit）：streamlit run app.py"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from nn.data import load_digits_data
from nn.functions import softmax, step
from nn.gradient import gradient_descent
from nn.trainer import train

st.set_page_config(page_title='深度學習：從感知機到反向傳播', layout='wide')
st.title('從感知機到誤差反向傳播')
st.caption('只用 NumPy 實作的兩層神經網路｜資工系 4B 張育嘉')
FONT = dict(family='Microsoft JhengHei, Noto Sans CJK TC, sans-serif')


@st.cache_data
def data():
    return load_digits_data()


t1, t2, t3, t4 = st.tabs(['① 感知機與 XOR', '② 梯度下降與學習率', '③ 訓練神經網路', '④ 手寫數字辨識'])

with t1:
    c1, c2 = st.columns([1, 2])
    with c1:
        preset = st.selectbox('邏輯閘預設值', ['AND', 'OR', 'NAND', '自訂'])
        P = {'AND': (0.5, 0.5, -0.7), 'OR': (0.5, 0.5, -0.2), 'NAND': (-0.5, -0.5, 0.7), '自訂': (1.0, -1.0, 0.0)}[preset]
        w1 = st.slider('w₁', -1.0, 1.0, P[0], 0.05, key=f'w1{preset}')
        w2 = st.slider('w₂', -1.0, 1.0, P[1], 0.05, key=f'w2{preset}')
        b = st.slider('b', -1.0, 1.0, P[2], 0.05, key=f'b{preset}')
        X = np.array([[0, 0], [1, 0], [0, 1], [1, 1]])
        y = step(X @ np.array([w1, w2]) + b)
        xor = np.array([0, 1, 1, 0])
        st.dataframe(pd.DataFrame({'x₁': X[:, 0], 'x₂': X[:, 1], '輸出 y': y, 'XOR 目標': xor}), hide_index=True)
        st.info('XOR 的 1 在對角線上，不論怎麼調都無法用一條直線全部分對；兩層感知機 AND(NAND, OR) 才能做到。'
                if not (y == xor).all() else '分對了 XOR？請再檢查一次。')
    with c2:
        g = np.linspace(-0.5, 1.5, 120); xx, yy = np.meshgrid(g, g)
        z = step(w1 * xx + w2 * yy + b)
        fig = go.Figure(go.Heatmap(x=g, y=g, z=z, colorscale=[[0, '#f3f4f6'], [1, '#c4b5fd']], showscale=False, opacity=0.8))
        fig.add_trace(go.Scatter(x=X[:, 0], y=X[:, 1], mode='markers+text', text=[f'y={v}' for v in y], textposition='top center',
                                 marker=dict(size=18, color=['#7c3aed' if v else 'white' for v in y], line=dict(color='black', width=1.5)), showlegend=False))
        fig.update_layout(height=460, font=FONT, title=f'{w1:.2f}·x₁ + {w2:.2f}·x₂ + {b:.2f} > 0 → 輸出 1（紫色）',
                          xaxis=dict(range=[-0.5, 1.5], title='x₁'), yaxis=dict(range=[-0.5, 1.5], title='x₂', scaleanchor='x'))
        st.plotly_chart(fig, use_container_width=True)

with t2:
    c1, c2 = st.columns([1, 2])
    with c1:
        lr = st.select_slider('學習率 η', [0.01, 0.05, 0.1, 0.3, 0.5, 0.9, 0.95, 1.0, 1.02], value=0.1)
        steps = st.slider('步數', 5, 100, 20)
        x0 = st.slider('起點 x₀', -4.0, 4.0, -3.0, 0.5); x1 = st.slider('起點 x₁', -4.0, 4.0, 3.5, 0.5)
        p = gradient_descent(lambda v: v[0] ** 2 + v[1] ** 2, [x0, x1], lr=lr, steps=steps)
        d = float(np.hypot(*p[-1]))
        st.metric('終點與最小值的距離', f'{d:.4g}')
        st.caption('每一步 x ← (1 − 2η)x：η 太小走很慢；0 < η < 0.5 穩定收斂；0.5 < η < 1 在兩側震盪；η > 1 發散。')
    with c2:
        g = np.linspace(-5, 5, 100)
        fig = go.Figure(go.Contour(x=g, y=g, z=np.add.outer(g ** 2, g ** 2), showscale=False, colorscale='Greys', opacity=0.35, contours=dict(coloring='lines')))
        q = p[np.all(np.abs(p) < 5, axis=1)]
        fig.add_trace(go.Scatter(x=q[:, 0], y=q[:, 1], mode='lines+markers', line=dict(color='#2563eb'), name='下降路徑'))
        fig.update_layout(height=480, font=FONT, title='f(x₀, x₁) = x₀² + x₁²', xaxis=dict(range=[-5, 5]), yaxis=dict(range=[-5, 5], scaleanchor='x'))
        st.plotly_chart(fig, use_container_width=True)

with t3:
    xtr, ttr, xte, tte, shape = data()
    c1, c2 = st.columns([1, 2])
    with c1:
        st.write(f'資料：8×8 手寫數字，訓練 {len(xtr)} 筆、測試 {len(xte)} 筆')
        hidden = st.slider('隱藏層神經元數', 4, 256, 64)
        opt = st.radio('最佳化方法', ['SGD', 'Momentum', 'Adam'], index=2, horizontal=True)
        lr = st.number_input('學習率（0 = 使用預設）', 0.0, 1.0, 0.0, 0.001, format='%.3f')
        epochs = st.slider('epoch', 5, 100, 30)
        go_train = st.button('開始訓練', type='primary', use_container_width=True)
    with c2:
        if go_train:
            bar = st.progress(0.0)
            net, h = train(xtr, ttr, xte, tte, hidden=hidden, optimizer=opt, lr=lr or None, epochs=epochs,
                           callback=lambda e, _: bar.progress(e / epochs, text=f'epoch {e}/{epochs}'))
            bar.empty(); st.session_state.net, st.session_state.hist = net, h
        if 'hist' in st.session_state:
            h = st.session_state.hist
            m1, m2, m3 = st.columns(3)
            m1.metric('測試正確率', f"{h['test_acc'][-1] * 100:.2f}%"); m2.metric('訓練正確率', f"{h['train_acc'][-1] * 100:.2f}%"); m3.metric('最後損失', f"{h['loss'][-1]:.4f}")
            fig = go.Figure()
            fig.add_trace(go.Scatter(y=h['loss'], name='訓練損失', yaxis='y2', line=dict(color='#d97706')))
            fig.add_trace(go.Scatter(y=np.array(h['train_acc']) * 100, name='訓練正確率 %', line=dict(color='#9ca3af')))
            fig.add_trace(go.Scatter(y=np.array(h['test_acc']) * 100, name='測試正確率 %', line=dict(color='#2563eb')))
            fig.update_layout(height=420, font=FONT, xaxis_title='epoch', yaxis=dict(title='正確率 %'), yaxis2=dict(title='損失', overlaying='y', side='right'),
                              legend=dict(orientation='h', y=1.12))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info('設定參數後按「開始訓練」。')

with t4:
    xtr, ttr, xte, tte, shape = data()
    if 'net' not in st.session_state:
        st.session_state.net, st.session_state.hist = train(xtr, ttr, xte, tte, epochs=30)
    net = st.session_state.net
    c1, c2 = st.columns([1, 1.3])
    with c1:
        i = st.number_input('測試樣本編號', 0, len(xte) - 1, 0)
        img = xte[i]
        noise = st.slider('加入雜訊（標準差）', 0.0, 0.5, 0.0, 0.05)
        if noise:
            img = np.clip(img + np.random.default_rng(int(i)).normal(0, noise, img.shape), 0, 1)
        fig = go.Figure(go.Heatmap(z=img.reshape(shape), colorscale='Greys', showscale=False))
        fig.update_layout(height=360, font=FONT, title=f'正確答案：{tte[i]}', yaxis=dict(autorange='reversed', scaleanchor='x'), xaxis=dict(visible=False))
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        prob = softmax(net.predict(img[None, :]))[0]
        st.subheader(f'預測：{prob.argmax()}（機率 {prob.max() * 100:.1f}%）')
        fig = go.Figure(go.Bar(x=list(range(10)), y=prob * 100, marker_color=['#2563eb' if k == prob.argmax() else '#cbd5e1' for k in range(10)],
                               text=[f'{p * 100:.1f}%' for p in prob], textposition='outside'))
        fig.update_layout(height=360, font=FONT, title='Softmax 輸出（各類別機率）', xaxis=dict(title='數字', dtick=1), yaxis=dict(title='%', range=[0, 110]))
        st.plotly_chart(fig, use_container_width=True)
