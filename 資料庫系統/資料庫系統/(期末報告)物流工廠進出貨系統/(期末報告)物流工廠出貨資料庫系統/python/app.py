"""物流工廠出貨資料庫系統｜Streamlit 前端（SQLite）
執行：streamlit run app.py
"""
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from logistics import db
from logistics.queries import QUERIES, BY_ID, tsql_blocks

st.set_page_config(page_title="物流出貨資料庫", page_icon="🚚", layout="wide")
if "conn" not in st.session_state:
    st.session_state.conn = db.connect()
conn = st.session_state.conn

st.title("🚚 物流工廠出貨資料庫系統")
st.caption("張育嘉 B2202803｜資料庫系統期末報告｜原版 SQL Server (T-SQL) → SQLite 移植＋Python 前端")
with st.sidebar:
    st.markdown("**資料庫**：SQLite（記憶體，每位使用者獨立）  \n**資料表**：8 張＋1 個檢視表  \n**約束**：PK、FK、CHECK、UNIQUE")
    if st.button("🔄 重設為原始測試資料"):
        st.session_state.conn = db.connect(); st.rerun()

t0, t1, t2, t3, t4 = st.tabs(["📊 營運總覽", "🧾 查詢 Q1–Q9", "🚚 出貨作業", "➕ 新增訂單", "🗂️ 資料表與 ER 圖"])

with t0:
    ov = db.q(conn, "SELECT * FROM v_出貨總覽")
    done = ov[ov["實際到貨時間"].notna()]
    ontime = (pd.to_datetime(done["實際到貨時間"]).dt.date.astype(str) <= done["預計到貨日"]).mean()
    rev = db.q(conn, "SELECT SUM(數量*成交單價) v FROM order_details")["v"][0]
    k = st.columns(4)
    k[0].metric("出貨單", len(ov)); k[1].metric("已送達", len(done))
    k[2].metric("準時送達率", f"{ontime:.1%}"); k[3].metric("訂單總金額", f"NT$ {rev:,.0f}")
    a, b = st.columns(2)
    sc = ov["出貨狀態"].value_counts().reset_index()
    a.plotly_chart(px.pie(sc, names="出貨狀態", values="count", hole=0.5, title="出貨狀態分布"), use_container_width=True)
    reg = db.q(conn, """SELECT c.區域, SUM(od.數量*od.成交單價) AS 金額 FROM orders o JOIN customers c ON o.客戶編號=c.客戶編號
                        JOIN order_details od ON o.訂單編號=od.訂單編號 GROUP BY c.區域""")
    b.plotly_chart(px.bar(reg, x="區域", y="金額", text_auto=",.0f", title="各區域訂單金額"), use_container_width=True)
    q4 = db.q(conn, BY_ID["Q4"]["sql"], BY_ID["Q4"]["params"])
    st.plotly_chart(px.bar(q4, x="車輛編號", y="平均裝載率", color="車型", text_auto=".1f",
                           title="各車輛 10 月平均裝載率（%）— Q4").update_layout(height=340), use_container_width=True)
    st.dataframe(ov, use_container_width=True, hide_index=True)

with t1:
    tsql = tsql_blocks()
    qid = st.radio("選擇查詢", [x["id"] for x in QUERIES], horizontal=True,
                   format_func=lambda i: i, captions=None)
    x = BY_ID[qid]
    st.subheader(f"{qid}. {x['title']}")
    params = {}
    if x["params"]:
        cols = st.columns(len(x["params"]))
        for c, (k_, v) in zip(cols, x["params"].items()):
            params[k_] = c.number_input(k_, value=v, step=500) if isinstance(v, int) else str(c.date_input(k_, date.fromisoformat(v)))
    st.dataframe(db.q(conn, x["sql"], params), use_container_width=True, hide_index=True)
    a, b = st.columns(2)
    a.markdown("**SQL Server（原版 T-SQL）**"); a.code(tsql[qid], language="sql")
    b.markdown("**SQLite（移植版）**"); b.code(x["sql"], language="sql")
    st.info("移植說明：" + x["note"])

with t2:
    names = db.status_names(conn)
    open_ = db.q(conn, "SELECT 出貨編號, 客戶名稱, 預計出貨日, 車牌號碼, 司機, 出貨狀態 FROM v_出貨總覽 WHERE 出貨狀態 NOT IN ('已送達','已取消') ORDER BY 預計出貨日")
    st.markdown("**未結案出貨單**"); st.dataframe(open_, use_container_width=True, hide_index=True)
    if len(open_):
        sid = st.selectbox("出貨單", open_["出貨編號"])
        cur = conn.execute("SELECT 出貨狀態編號 FROM shipments WHERE 出貨編號=?", (sid,)).fetchone()[0]
        w = db.shipment_weight(conn, sid)
        st.write(f"目前狀態：**{names[cur]}**　貨重：**{w:,.1f} kg**")
        a, b = st.columns(2)
        with a.form("assign"):
            st.markdown("**派車**（檢查：車輛可用、載重、當日未占用、司機在職）")
            vs = db.q(conn, "SELECT 車輛編號, 車牌號碼||'｜'||車型||'｜'||狀態 AS 說明 FROM vehicles")
            ds = db.q(conn, "SELECT 員工編號, 姓名||'｜'||狀態 AS 說明 FROM staff WHERE 職位='司機'")
            v = st.selectbox("車輛", vs["車輛編號"], format_func=lambda i: f"{i}｜{vs.set_index('車輛編號').loc[i,'說明']}")
            d = st.selectbox("司機", ds["員工編號"], format_func=lambda i: f"{i}｜{ds.set_index('員工編號').loc[i,'說明']}")
            if st.form_submit_button("派車"):
                try:
                    db.assign(conn, sid, v, d); st.success(f"已派 {v}／{d}"); st.rerun()
                except db.BizError as e:
                    st.error(str(e))
        with b.form("adv"):
            st.markdown("**更新狀態**（狀態機：只能往合法的下一步）")
            opts = db.NEXT[cur]
            if opts:
                new = st.selectbox("改成", opts, format_func=lambda n: names[n])
                note = st.text_input("備註（選填）")
                if st.form_submit_button("更新"):
                    try:
                        db.advance(conn, sid, new, note=note or None); st.success("已更新"); st.rerun()
                    except db.BizError as e:
                        st.error(str(e))
            else:
                st.form_submit_button("已結案", disabled=True)
    st.graphviz_chart("""digraph{rankdir=LR; node[shape=box,style="rounded,filled",fillcolor="#eff6ff",fontname="Noto Sans CJK TC"];
      待揀貨->揀貨中->已出貨->運送中->已送達; 揀貨中->配送異常; 已出貨->配送異常; 運送中->配送異常; 配送異常->運送中;
      待揀貨->已取消; 揀貨中->已取消; 配送異常->已取消; 已送達[fillcolor="#dcfce7"]; 已取消[fillcolor="#fee2e2"]; 配送異常[fillcolor="#fef3c7"]}""")

with t3:
    cs = db.q(conn, "SELECT 客戶編號, 客戶名稱 FROM customers")
    ps = db.q(conn, "SELECT 產品編號, 產品名稱, 單價, 單位重量kg FROM products")
    with st.form("order"):
        a, b, c, d = st.columns(4)
        cust = a.selectbox("客戶", cs["客戶編號"], format_func=lambda i: cs.set_index("客戶編號").loc[i, "客戶名稱"])
        od = b.date_input("訂單日期", date(2026, 10, 21)); due = c.date_input("要求交期", date(2026, 10, 24))
        pay = d.selectbox("付款方式", ["月結", "貨到付款", "預付"])
        ed = st.data_editor(ps.assign(數量=0), disabled=["產品編號", "產品名稱", "單價", "單位重量kg"], hide_index=True,
                            use_container_width=True)
        if st.form_submit_button("建立訂單"):
            items = {r.產品編號: int(r.數量) for r in ed.itertuples() if r.數量 > 0}
            try:
                oid, sid = db.create_order(conn, cust, str(od), str(due), pay, items)
                st.success(f"已建立訂單 {oid} 與出貨單 {sid}（待揀貨）。到「出貨作業」派車。")
            except db.BizError as e:
                st.error(str(e))

with t4:
    st.graphviz_chart("""digraph{rankdir=LR; node[shape=record,fontname="Noto Sans CJK TC",fontsize=11];
      customers[label="customers|客戶編號 PK\\l客戶名稱\\l區域\\l"]; orders[label="orders|訂單編號 PK\\l客戶編號 FK\\l訂單日期／要求交期\\l"];
      products[label="products|產品編號 PK\\l單價\\l單位重量kg\\l"]; order_details[label="order_details|訂單編號 PK,FK\\l產品編號 PK,FK\\l數量／成交單價\\l"];
      shipments[label="shipments|出貨編號 PK\\l訂單編號 FK\\l揀貨員／司機 FK\\l車輛編號 FK\\l出貨狀態編號 FK\\l出貨比例\\l"];
      staff[label="staff|員工編號 PK\\l職位 CHECK\\l"]; vehicles[label="vehicles|車輛編號 PK\\l最大載重kg\\l"]; shipment_status[label="shipment_status|狀態編號 PK\\l"];
      customers->orders[label="1:N"]; orders->order_details[label="1:N"]; products->order_details[label="1:N"]; orders->shipments[label="1:N 分批"];
      staff->shipments; vehicles->shipments; shipment_status->shipments}""")
    t = st.selectbox("瀏覽資料表", ["shipments", "orders", "order_details", "customers", "products", "vehicles", "staff", "shipment_status"])
    st.dataframe(db.q(conn, f"SELECT * FROM {t}"), use_container_width=True, hide_index=True)
