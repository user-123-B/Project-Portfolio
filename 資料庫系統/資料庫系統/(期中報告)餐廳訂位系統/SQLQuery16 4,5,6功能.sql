USE [餐廳訂位系統]
---4. 查詢十桌的使用情況及當日是否有預約
SELECT 
    t.餐桌編號, 
    t.座位數, 
    t.狀態, 
    t.位置區域, 
    t.餐桌類型,
    CASE 
        WHEN r.訂位編號 IS NOT NULL THEN '有預約'
        ELSE '無預約'
    END AS 當日預約狀態,
    r.訂位日期,
    r.開始時間,
    r.結束時間,
    r.用餐人數
FROM 
    (
        SELECT TOP 10 *
        FROM tables
        ORDER BY NEWID()
    ) AS t
LEFT JOIN 
    reservations AS r 
    ON t.餐桌編號 = r.餐桌編號 
    AND r.訂位日期 = CAST(GETDATE() AS DATE);
---5. 查詢七位服務人員負責的訂位及座位安排
SELECT TOP 7
    s.員工編號,
    s.姓名 AS 員工姓名,
    s.職位,
    COUNT(r.訂位編號) AS 負責訂位數量,
    STRING_AGG(r.訂位編號, ', ') AS 訂位編號列表,
    STRING_AGG(t.餐桌編號, ', ') AS 負責餐桌列表
FROM 
    staff s
LEFT JOIN 
    reservations r ON s.員工編號 = r.員工編號
LEFT JOIN 
    tables t ON r.餐桌編號 = t.餐桌編號
GROUP BY 
    s.員工編號, s.姓名, s.職位
ORDER BY 
    負責訂位數量 DESC;
---6. 查詢六位顧客過去 6 個月內的訂位歷史
SELECT TOP 6
    c.顧客編號,
    c.姓名 AS 顧客姓名,
    c.聯絡電話,
    COUNT(r.訂位編號) AS 訂位次數,
    STRING_AGG(r.訂位編號, ', ') AS 訂位編號列表,
    STRING_AGG(CONVERT(VARCHAR, r.訂位日期, 120), ', ') AS 訂位日期列表
FROM 
    customers c
LEFT JOIN 
    reservations r ON c.顧客編號 = r.顧客編號
WHERE 
    r.訂位日期 >= DATEADD(MONTH, -6, GETDATE())
GROUP BY 
    c.顧客編號, c.姓名, c.聯絡電話
ORDER BY 
    訂位次數 DESC;

