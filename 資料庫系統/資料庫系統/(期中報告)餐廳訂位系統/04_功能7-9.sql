USE [餐廳訂位系統]
---7. 列出四月份所有已取消的訂位
SELECT 
    r.訂位編號,
    c.姓名 AS 顧客姓名,
    c.聯絡電話,
    t.餐桌編號,
    t.座位數,
    r.訂位日期,
    r.開始時間,
    r.結束時間,
    r.用餐人數,
    bs.狀態名稱 AS 訂位狀態,
    r.特殊需求
FROM 
    reservations r
JOIN 
    customers c ON r.顧客編號 = c.顧客編號
JOIN 
    tables t ON r.餐桌編號 = t.餐桌編號
JOIN 
    booking_status bs ON r.訂位狀態編號 = bs.狀態編號
WHERE 
    r.訂位日期 BETWEEN '2025-04-01' AND '2025-04-30'
    AND bs.狀態名稱 = '已取消';
---8. 列出當4月5日至10日所有已確認但尚未入座的訂位
SELECT 
    r.訂位編號,
    c.姓名 AS 顧客姓名,
    t.餐桌編號,
    t.位置區域,
    t.餐桌類型,
    r.訂位日期,
    r.開始時間,
    r.結束時間,
    r.用餐人數,
    r.特殊需求,
    s.姓名 AS 負責員工
FROM 
    reservations r
JOIN 
    customers c ON r.顧客編號 = c.顧客編號
JOIN 
    tables t ON r.餐桌編號 = t.餐桌編號
JOIN 
    booking_status bs ON r.訂位狀態編號 = bs.狀態編號
LEFT JOIN 
    staff s ON r.員工編號 = s.員工編號
WHERE 
    r.訂位日期 BETWEEN '2025-04-05' AND '2025-04-10'
    AND bs.狀態名稱 = '已確認'
ORDER BY 
    r.訂位日期, r.開始時間;
---9. 分析 2025/4/1~4/30 的訂位趨勢：每日訂位數、取消率、平均人數、餐桌類型分布每日訂位總數與取消率、平均人數
WITH 日期範圍 AS (
    SELECT DATEADD(DAY, number, '2025-04-01') AS 日期
    FROM master..spt_values
    WHERE type = 'P' 
    AND number BETWEEN 0 AND DATEDIFF(DAY, '2025-04-01', '2025-04-30')
),
每日訂位數據 AS (
    SELECT 
        d.日期 AS 訂位日期,
        COUNT(r.訂位編號) AS 每日訂位總數,
        SUM(CASE WHEN bs.狀態名稱 = '已取消' THEN 1 ELSE 0 END) AS 取消數量,
        AVG(CAST(r.用餐人數 AS FLOAT)) AS 平均人數,
        STUFF((
            SELECT DISTINCT ', ' + t2.餐桌類型
            FROM reservations r2
            JOIN tables t2 ON r2.餐桌編號 = t2.餐桌編號
            WHERE r2.訂位日期 = d.日期
            FOR XML PATH('')
        ), 1, 2, '') AS 餐桌類型分布
    FROM 
        日期範圍 d
    LEFT JOIN 
        reservations r ON d.日期 = r.訂位日期
    LEFT JOIN 
        booking_status bs ON r.訂位狀態編號 = bs.狀態編號
    GROUP BY 
        d.日期
)
SELECT 
    訂位日期,
    每日訂位總數,
    取消數量,
    CASE 
        WHEN 每日訂位總數 = 0 THEN 0 
        ELSE CAST(取消數量 AS FLOAT) / 每日訂位總數 * 100 
    END AS 取消率百分比,
    ROUND(COALESCE(平均人數, 0), 1) AS 平均人數,
    COALESCE(餐桌類型分布, '無訂位') AS 餐桌類型分布
FROM 
    每日訂位數據
ORDER BY 
    訂位日期;