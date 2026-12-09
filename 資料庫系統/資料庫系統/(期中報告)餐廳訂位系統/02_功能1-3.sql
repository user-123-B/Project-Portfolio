USE [餐廳訂位系統]
---1. 查詢 4 月 5 日晚間 7 點到9點可預訂的座位
SELECT t.餐桌編號, t.座位數, t.位置區域, t.餐桌類型
FROM tables t
WHERE t.狀態 = '可用'
AND t.餐桌編號 NOT IN (
    SELECT r.餐桌編號
    FROM reservations r
    WHERE r.訂位日期 = '2025-04-05'
    AND (
        (r.開始時間 < '21:00' AND r.結束時間 > '19:00')
    )
    AND r.訂位狀態編號 IN (1, 3, 4) -- 已確認、未確認、入座狀態
)
ORDER BY t.座位數 DESC;
---2. 查詢十位顧客的訂位紀錄
SELECT TOP 10 
    c.顧客編號, c.姓名, c.聯絡電話,
    r.訂位編號, r.訂位日期, r.開始時間, r.結束時間, r.用餐人數,
    bs.狀態名稱 AS 訂位狀態,
    t.餐桌編號, t.座位數, t.位置區域
FROM customers c
JOIN reservations r ON c.顧客編號 = r.顧客編號
JOIN booking_status bs ON r.訂位狀態編號 = bs.狀態編號
JOIN tables t ON r.餐桌編號 = t.餐桌編號
ORDER BY r.訂位日期, r.開始時間;
---3. 查詢4月01日至4月15日的所有訂位情況
SELECT 
    r.訂位編號, r.訂位日期, r.開始時間, r.結束時間,
    c.顧客編號, c.姓名 AS 顧客姓名, c.聯絡電話,
    t.餐桌編號, t.座位數, t.位置區域, t.餐桌類型,
    bs.狀態名稱 AS 訂位狀態,
    s.姓名 AS 服務人員
FROM reservations r
JOIN customers c ON r.顧客編號 = c.顧客編號
JOIN tables t ON r.餐桌編號 = t.餐桌編號
JOIN booking_status bs ON r.訂位狀態編號 = bs.狀態編號
LEFT JOIN staff s ON r.員工編號 = s.員工編號
WHERE r.訂位日期 BETWEEN '2025-04-01' AND '2025-04-15'
ORDER BY r.訂位日期, r.開始時間;

