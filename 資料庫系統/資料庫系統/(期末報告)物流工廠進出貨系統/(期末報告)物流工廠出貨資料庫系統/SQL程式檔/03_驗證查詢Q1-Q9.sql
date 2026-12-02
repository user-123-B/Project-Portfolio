/* 03_驗證查詢Q1-Q9.sql */
USE logisticsShipping;
GO

-- Q1. 查詢 10 月 15 日可派遣且載重至少 3,000 公斤的車輛
DECLARE @派車日 DATE = '2026-10-15';
DECLARE @需求載重 INT = 3000;

SELECT v.車輛編號, v.車牌號碼, v.車型, v.最大載重kg
FROM vehicles v
WHERE v.狀態 = N'可用'
  AND v.最大載重kg >= @需求載重
  AND v.車輛編號 NOT IN (
        SELECT s.車輛編號
        FROM shipments s
        WHERE s.預計出貨日 = @派車日
          AND s.車輛編號 IS NOT NULL
          AND s.出貨狀態編號 <> 7          -- 已取消的出貨不占用車輛
  )
ORDER BY v.最大載重kg, v.車輛編號;
GO

-- Q2. 查詢金額前十大訂單的品項數、總數量、總重量與總金額
SELECT TOP 10
       o.訂單編號, c.客戶名稱, o.訂單日期,
       COUNT(*)                          AS 品項數,
       SUM(od.數量)                      AS 總數量,
       SUM(od.數量 * p.單位重量kg)       AS 總重量kg,
       SUM(od.數量 * od.成交單價)        AS 總金額
FROM orders o
JOIN customers c      ON o.客戶編號 = c.客戶編號
JOIN order_details od ON o.訂單編號 = od.訂單編號
JOIN products p       ON od.產品編號 = p.產品編號
GROUP BY o.訂單編號, c.客戶名稱, o.訂單日期
ORDER BY 總金額 DESC;
GO

-- Q3. 查詢 10 月 1 日至 15 日的所有出貨單
SELECT s.出貨編號, s.預計出貨日, c.客戶名稱, c.區域,
       v.車牌號碼, d.姓名 AS 司機, ss.狀態名稱 AS 出貨狀態
FROM shipments s
JOIN orders o           ON s.訂單編號 = o.訂單編號
JOIN customers c        ON o.客戶編號 = c.客戶編號
JOIN shipment_status ss ON s.出貨狀態編號 = ss.狀態編號
LEFT JOIN vehicles v    ON s.車輛編號 = v.車輛編號   -- 取消或未派車的出貨單仍要列出
LEFT JOIN staff d       ON s.司機編號 = d.員工編號
WHERE s.預計出貨日 BETWEEN '2026-10-01' AND '2026-10-15'
ORDER BY s.預計出貨日, s.出貨編號;
GO

-- Q4. 分析各車輛 10 月的出車趟數、總載運重量與平均裝載率
WITH 出貨重量 AS (
    SELECT s.出貨編號, s.車輛編號,
           SUM(od.數量 * p.單位重量kg) * s.出貨比例 AS 重量kg   -- 分批出貨依比例計算
    FROM shipments s
    JOIN order_details od ON s.訂單編號 = od.訂單編號
    JOIN products p       ON od.產品編號 = p.產品編號
    WHERE s.實際出貨時間 IS NOT NULL
      AND s.實際出貨時間 >= '20261001' AND s.實際出貨時間 < '20261101'
    GROUP BY s.出貨編號, s.車輛編號, s.出貨比例
)
SELECT v.車輛編號, v.車型, v.最大載重kg,
       COUNT(w.出貨編號)                                    AS 出車趟數,
       ISNULL(SUM(w.重量kg), 0)                             AS 總載運kg,
       CAST(ISNULL(AVG(w.重量kg * 100.0 / v.最大載重kg), 0)
            AS DECIMAL(5,1))                                AS 平均裝載率
FROM vehicles v
LEFT JOIN 出貨重量 w ON v.車輛編號 = w.車輛編號
GROUP BY v.車輛編號, v.車型, v.最大載重kg
ORDER BY 出車趟數 DESC, v.車輛編號;
GO

-- Q5. 查詢各司機負責的出貨單與配送客戶
SELECT d.員工編號, d.姓名, d.狀態,
       COUNT(s.出貨編號) AS 出貨單數,
       STRING_AGG(s.出貨編號, ', ')
           WITHIN GROUP (ORDER BY s.出貨編號) AS 出貨編號清單,
       STRING_AGG(c.區域, ', ')
           WITHIN GROUP (ORDER BY s.出貨編號) AS 配送區域
FROM staff d
LEFT JOIN shipments s ON d.員工編號 = s.司機編號
LEFT JOIN orders o    ON s.訂單編號 = o.訂單編號
LEFT JOIN customers c ON o.客戶編號 = c.客戶編號
WHERE d.職位 = N'司機'
GROUP BY d.員工編號, d.姓名, d.狀態
ORDER BY 出貨單數 DESC, d.員工編號;
GO

-- Q6. 依出貨金額排名產品（不含已取消訂單）
SELECT RANK() OVER (ORDER BY SUM(od.數量 * od.成交單價) DESC) AS 排名,
       p.產品編號, p.產品名稱, p.類別,
       SUM(od.數量)               AS 總數量,
       SUM(od.數量 * od.成交單價) AS 總金額
FROM order_details od
JOIN products p ON od.產品編號 = p.產品編號
WHERE od.訂單編號 NOT IN (SELECT 訂單編號 FROM shipments WHERE 出貨狀態編號 = 7)
GROUP BY p.產品編號, p.產品名稱, p.類別
ORDER BY 排名;
GO

-- Q7. 列出延遲送達的出貨單與延遲天數
SELECT s.出貨編號, c.客戶名稱, c.區域,
       s.預計到貨日,
       CAST(s.實際到貨時間 AS DATE)                                  AS 實際到貨日,
       DATEDIFF(DAY, s.預計到貨日, CAST(s.實際到貨時間 AS DATE))     AS 延遲天數,
       d.姓名 AS 司機, s.備註
FROM shipments s
JOIN orders o     ON s.訂單編號 = o.訂單編號
JOIN customers c  ON o.客戶編號 = c.客戶編號
LEFT JOIN staff d ON s.司機編號 = d.員工編號
WHERE s.實際到貨時間 IS NOT NULL
  AND CAST(s.實際到貨時間 AS DATE) > s.預計到貨日
ORDER BY 延遲天數 DESC, s.出貨編號;
GO

-- Q8. 列出尚未出車的待辦出貨單並依交期排序（以 10 月 20 日為基準）
DECLARE @今天 DATE = '2026-10-20';

SELECT s.出貨編號, o.訂單編號, c.客戶名稱, o.要求交期,
       DATEDIFF(DAY, @今天, o.要求交期) AS 距交期天數,
       ss.狀態名稱 AS 出貨狀態,
       ISNULL(pk.姓名, N'未指派')       AS 揀貨員,
       SUM(od.數量 * p.單位重量kg)      AS 總重量kg
FROM shipments s
JOIN orders o           ON s.訂單編號 = o.訂單編號
JOIN customers c        ON o.客戶編號 = c.客戶編號
JOIN shipment_status ss ON s.出貨狀態編號 = ss.狀態編號
JOIN order_details od   ON o.訂單編號 = od.訂單編號
JOIN products p         ON od.產品編號 = p.產品編號
LEFT JOIN staff pk      ON s.揀貨員編號 = pk.員工編號
WHERE ss.狀態名稱 IN (N'待揀貨', N'揀貨中', N'配送異常')
GROUP BY s.出貨編號, o.訂單編號, c.客戶名稱, o.要求交期, ss.狀態名稱, pk.姓名
ORDER BY o.要求交期, s.出貨編號;
GO

-- Q9. 分析 10 月 1 日至 20 日每日出貨數、準時送達率與配送區域
WITH 日期 AS (                                   -- 遞迴 CTE 產生日期序列
    SELECT CAST('2026-10-01' AS DATE) AS 日
    UNION ALL
    SELECT DATEADD(DAY, 1, 日) FROM 日期 WHERE 日 < '2026-10-20'
),
當日出貨 AS (
    SELECT CAST(s.實際出貨時間 AS DATE) AS 日, s.出貨編號, c.區域,
           CASE WHEN s.實際到貨時間 IS NOT NULL
                 AND CAST(s.實際到貨時間 AS DATE) <= s.預計到貨日 THEN 1 ELSE 0 END AS 準時,
           CASE WHEN s.實際到貨時間 IS NOT NULL THEN 1 ELSE 0 END AS 已送達
    FROM shipments s
    JOIN orders o    ON s.訂單編號 = o.訂單編號
    JOIN customers c ON o.客戶編號 = c.客戶編號
    WHERE s.實際出貨時間 IS NOT NULL
)
SELECT d.日 AS 出貨日期,
       COUNT(x.出貨編號) AS 出貨數,
       ISNULL(SUM(x.已送達), 0) AS 已送達數,
       ISNULL(SUM(x.準時), 0)   AS 準時數,
       CASE WHEN SUM(x.已送達) > 0
            THEN CAST(SUM(x.準時) * 100.0 / SUM(x.已送達) AS DECIMAL(5,1)) END AS 準時率,
       STRING_AGG(x.區域, ', ') AS 配送區域
FROM 日期 d
LEFT JOIN 當日出貨 x ON d.日 = x.日
GROUP BY d.日
ORDER BY d.日
OPTION (MAXRECURSION 31);
GO
