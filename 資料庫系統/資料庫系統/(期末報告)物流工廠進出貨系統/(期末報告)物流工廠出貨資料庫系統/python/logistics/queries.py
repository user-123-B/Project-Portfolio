"""Q1–Q9 的 SQLite 版本。與 SQL Server 原版的差異寫在 note。"""
import re
from pathlib import Path

QUERIES = [
    dict(id="Q1", title="指定日期可派遣、載重足夠的車輛", params={"派車日": "2026-10-15", "需求載重": 3000},
         note="DECLARE 變數改成具名參數 :派車日、:需求載重。",
         sql="""SELECT v.車輛編號, v.車牌號碼, v.車型, v.最大載重kg
FROM vehicles v
WHERE v.狀態 = '可用'
  AND v.最大載重kg >= :需求載重
  AND v.車輛編號 NOT IN (
        SELECT s.車輛編號 FROM shipments s
        WHERE s.預計出貨日 = :派車日 AND s.車輛編號 IS NOT NULL AND s.出貨狀態編號 <> 7)
ORDER BY v.最大載重kg, v.車輛編號"""),
    dict(id="Q2", title="金額前十大訂單（品項數、總數量、總重量、總金額）", params={},
         note="TOP 10 改成 LIMIT 10。",
         sql="""SELECT o.訂單編號, c.客戶名稱, o.訂單日期,
       COUNT(*) AS 品項數, SUM(od.數量) AS 總數量,
       ROUND(SUM(od.數量 * p.單位重量kg), 2) AS 總重量kg,
       SUM(od.數量 * od.成交單價) AS 總金額
FROM orders o
JOIN customers c      ON o.客戶編號 = c.客戶編號
JOIN order_details od ON o.訂單編號 = od.訂單編號
JOIN products p       ON od.產品編號 = p.產品編號
GROUP BY o.訂單編號, c.客戶名稱, o.訂單日期
ORDER BY 總金額 DESC
LIMIT 10"""),
    dict(id="Q3", title="期間內的所有出貨單", params={"起": "2026-10-01", "迄": "2026-10-15"},
         note="語法相同，日期改成參數。",
         sql="""SELECT s.出貨編號, s.預計出貨日, c.客戶名稱, c.區域,
       v.車牌號碼, d.姓名 AS 司機, ss.狀態名稱 AS 出貨狀態
FROM shipments s
JOIN orders o           ON s.訂單編號 = o.訂單編號
JOIN customers c        ON o.客戶編號 = c.客戶編號
JOIN shipment_status ss ON s.出貨狀態編號 = ss.狀態編號
LEFT JOIN vehicles v    ON s.車輛編號 = v.車輛編號
LEFT JOIN staff d       ON s.司機編號 = d.員工編號
WHERE s.預計出貨日 BETWEEN :起 AND :迄
ORDER BY s.預計出貨日, s.出貨編號"""),
    dict(id="Q4", title="各車輛當月出車趟數、載運重量與平均裝載率", params={"月初": "2026-10-01", "下月初": "2026-11-01"},
         note="ISNULL 改 IFNULL；CAST(... AS DECIMAL(5,1)) 改 ROUND(..., 1)。",
         sql="""WITH 出貨重量 AS (
    SELECT s.出貨編號, s.車輛編號, SUM(od.數量 * p.單位重量kg) * s.出貨比例 AS 重量kg
    FROM shipments s
    JOIN order_details od ON s.訂單編號 = od.訂單編號
    JOIN products p       ON od.產品編號 = p.產品編號
    WHERE s.實際出貨時間 IS NOT NULL AND s.實際出貨時間 >= :月初 AND s.實際出貨時間 < :下月初
    GROUP BY s.出貨編號, s.車輛編號, s.出貨比例)
SELECT v.車輛編號, v.車型, v.最大載重kg,
       COUNT(w.出貨編號) AS 出車趟數,
       ROUND(IFNULL(SUM(w.重量kg), 0), 1) AS 總載運kg,
       ROUND(IFNULL(AVG(w.重量kg * 100.0 / v.最大載重kg), 0), 1) AS 平均裝載率
FROM vehicles v
LEFT JOIN 出貨重量 w ON v.車輛編號 = w.車輛編號
GROUP BY v.車輛編號, v.車型, v.最大載重kg
ORDER BY 出車趟數 DESC, v.車輛編號"""),
    dict(id="Q5", title="各司機負責的出貨單與配送區域", params={},
         note="STRING_AGG ... WITHIN GROUP (ORDER BY) 改成先在子查詢排序、再用 group_concat。",
         sql="""SELECT 員工編號, 姓名, 狀態, COUNT(出貨編號) AS 出貨單數,
       IFNULL(group_concat(出貨編號, ', '), '') AS 出貨編號清單,
       IFNULL(group_concat(區域, ', '), '') AS 配送區域
FROM (SELECT d.員工編號, d.姓名, d.狀態, s.出貨編號, c.區域
      FROM staff d
      LEFT JOIN shipments s ON d.員工編號 = s.司機編號
      LEFT JOIN orders o    ON s.訂單編號 = o.訂單編號
      LEFT JOIN customers c ON o.客戶編號 = c.客戶編號
      WHERE d.職位 = '司機'
      ORDER BY d.員工編號, s.出貨編號)
GROUP BY 員工編號, 姓名, 狀態
ORDER BY 出貨單數 DESC, 員工編號"""),
    dict(id="Q6", title="產品出貨金額排名（排除已取消）", params={},
         note="RANK() OVER 視窗函數 SQLite 3.25 起支援，語法相同。",
         sql="""SELECT RANK() OVER (ORDER BY SUM(od.數量 * od.成交單價) DESC) AS 排名,
       p.產品編號, p.產品名稱, p.類別,
       SUM(od.數量) AS 總數量, SUM(od.數量 * od.成交單價) AS 總金額
FROM order_details od
JOIN products p ON od.產品編號 = p.產品編號
WHERE od.訂單編號 NOT IN (SELECT 訂單編號 FROM shipments WHERE 出貨狀態編號 = 7)
GROUP BY p.產品編號, p.產品名稱, p.類別
ORDER BY 排名"""),
    dict(id="Q7", title="延遲送達的出貨單與延遲天數", params={},
         note="DATEDIFF(DAY, a, b) 改成 julianday(b) - julianday(a)；CAST(x AS DATE) 改 date(x)。",
         sql="""SELECT s.出貨編號, c.客戶名稱, c.區域, s.預計到貨日,
       date(s.實際到貨時間) AS 實際到貨日,
       CAST(julianday(date(s.實際到貨時間)) - julianday(s.預計到貨日) AS INTEGER) AS 延遲天數,
       d.姓名 AS 司機, s.備註
FROM shipments s
JOIN orders o     ON s.訂單編號 = o.訂單編號
JOIN customers c  ON o.客戶編號 = c.客戶編號
LEFT JOIN staff d ON s.司機編號 = d.員工編號
WHERE s.實際到貨時間 IS NOT NULL AND date(s.實際到貨時間) > s.預計到貨日
ORDER BY 延遲天數 DESC, s.出貨編號"""),
    dict(id="Q8", title="尚未出車的待辦出貨單（依交期排序）", params={"今天": "2026-10-20"},
         note="DATEDIFF 改 julianday 相減；ISNULL 改 IFNULL。",
         sql="""SELECT s.出貨編號, o.訂單編號, c.客戶名稱, o.要求交期,
       CAST(julianday(o.要求交期) - julianday(:今天) AS INTEGER) AS 距交期天數,
       ss.狀態名稱 AS 出貨狀態, IFNULL(pk.姓名, '未指派') AS 揀貨員,
       ROUND(SUM(od.數量 * p.單位重量kg), 2) AS 總重量kg
FROM shipments s
JOIN orders o           ON s.訂單編號 = o.訂單編號
JOIN customers c        ON o.客戶編號 = c.客戶編號
JOIN shipment_status ss ON s.出貨狀態編號 = ss.狀態編號
JOIN order_details od   ON o.訂單編號 = od.訂單編號
JOIN products p         ON od.產品編號 = p.產品編號
LEFT JOIN staff pk      ON s.揀貨員編號 = pk.員工編號
WHERE ss.狀態名稱 IN ('待揀貨', '揀貨中', '配送異常')
GROUP BY s.出貨編號, o.訂單編號, c.客戶名稱, o.要求交期, ss.狀態名稱, pk.姓名
ORDER BY o.要求交期, s.出貨編號"""),
    dict(id="Q9", title="每日出貨數、準時送達率與配送區域", params={"起": "2026-10-01", "迄": "2026-10-20"},
         note="遞迴 CTE 要寫 WITH RECURSIVE，DATEADD 改 date(日, '+1 day')；不需要 OPTION (MAXRECURSION)。",
         sql="""WITH RECURSIVE 日期(日) AS (
    SELECT :起
    UNION ALL
    SELECT date(日, '+1 day') FROM 日期 WHERE 日 < :迄),
當日出貨 AS (
    SELECT date(s.實際出貨時間) AS 日, s.出貨編號, c.區域,
           CASE WHEN s.實際到貨時間 IS NOT NULL AND date(s.實際到貨時間) <= s.預計到貨日 THEN 1 ELSE 0 END AS 準時,
           CASE WHEN s.實際到貨時間 IS NOT NULL THEN 1 ELSE 0 END AS 已送達
    FROM shipments s
    JOIN orders o    ON s.訂單編號 = o.訂單編號
    JOIN customers c ON o.客戶編號 = c.客戶編號
    WHERE s.實際出貨時間 IS NOT NULL)
SELECT d.日 AS 出貨日期, COUNT(x.出貨編號) AS 出貨數,
       IFNULL(SUM(x.已送達), 0) AS 已送達數, IFNULL(SUM(x.準時), 0) AS 準時數,
       CASE WHEN SUM(x.已送達) > 0 THEN ROUND(SUM(x.準時) * 100.0 / SUM(x.已送達), 1) END AS 準時率,
       group_concat(x.區域, ', ') AS 配送區域
FROM 日期 d
LEFT JOIN 當日出貨 x ON d.日 = x.日
GROUP BY d.日
ORDER BY d.日"""),
]
BY_ID = {q["id"]: q for q in QUERIES}


def tsql_blocks():
    """從 SQL Server 原始檔切出每一題的 T-SQL 原文，供介面並排對照"""
    p = Path(__file__).resolve().parent.parent / "sql" / "sqlserver" / "03_驗證查詢Q1-Q9.sql"
    text = p.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    parts = re.split(r"\n(?=-- Q\d\.)", text)
    out = {}
    for part in parts:
        m = re.match(r"-- (Q\d)\.", part)
        if m:
            out[m.group(1)] = re.sub(r"\nGO\s*$", "", part.strip())
    return out
