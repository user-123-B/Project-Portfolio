PRAGMA foreign_keys = ON;
/* =========================================================
   物流工廠出貨資料庫系統  logisticsShipping
   01_建立資料庫與資料表.sql   （SQLite 版，由 tools_convert.py 自動轉換）
   ========================================================= */

-- 依參照順序反向刪除既有物件
DROP VIEW IF EXISTS v_出貨總覽;
DROP TABLE IF EXISTS shipments;
DROP TABLE IF EXISTS order_details;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS vehicles;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS shipment_status;

-- 1. 出貨狀態
CREATE TABLE shipment_status (
    狀態編號   INT           PRIMARY KEY,
    狀態名稱   NVARCHAR(10)  NOT NULL UNIQUE,
    狀態描述   NVARCHAR(100) NULL
);

-- 2. 員工（倉管員、司機、調度員、主管）
CREATE TABLE staff (
    員工編號   CHAR(4)       PRIMARY KEY,
    姓名       NVARCHAR(20)  NOT NULL,
    職位       NVARCHAR(10)  NOT NULL
        CHECK (職位 IN ('物流主管', '調度員', '倉管員', '司機')),
    聯絡電話   VARCHAR(15)   NOT NULL,
    到職日期   DATE          NOT NULL,
    狀態       NVARCHAR(5)   NOT NULL DEFAULT '在職'
        CHECK (狀態 IN ('在職', '休假', '離職'))
);

-- 3. 車輛
CREATE TABLE vehicles (
    車輛編號   CHAR(3)       PRIMARY KEY,
    車牌號碼   VARCHAR(10)   NOT NULL UNIQUE,
    車型       NVARCHAR(20)  NOT NULL,
    最大載重kg INT           NOT NULL CHECK (最大載重kg > 0),
    狀態       NVARCHAR(5)   NOT NULL DEFAULT '可用'
        CHECK (狀態 IN ('可用', '保養中', '維修中'))
);

-- 4. 客戶
CREATE TABLE customers (
    客戶編號   CHAR(5)       PRIMARY KEY,
    客戶名稱   NVARCHAR(50)  NOT NULL,
    聯絡人     NVARCHAR(20)  NOT NULL,
    聯絡電話   VARCHAR(15)   NOT NULL,
    送貨地址   NVARCHAR(100) NOT NULL,
    區域       NVARCHAR(5)   NOT NULL CHECK (區域 IN ('北部', '中部', '南部'))
);

-- 5. 產品
CREATE TABLE products (
    產品編號   CHAR(5)       PRIMARY KEY,
    產品名稱   NVARCHAR(50)  NOT NULL,
    類別       NVARCHAR(10)  NOT NULL,
    單位       NVARCHAR(5)   NOT NULL,
    單價       DECIMAL(10,2) NOT NULL CHECK (單價 >= 0),
    單位重量kg DECIMAL(8,2)  NOT NULL CHECK (單位重量kg > 0)
);

-- 6. 訂單（表頭）
CREATE TABLE orders (
    訂單編號   CHAR(9)       PRIMARY KEY,
    客戶編號   CHAR(5)       NOT NULL REFERENCES customers(客戶編號),
    訂單日期   DATE          NOT NULL,
    要求交期   DATE          NOT NULL,
    付款方式   NVARCHAR(10)  NOT NULL,
    備註       NVARCHAR(100) NULL,
    CONSTRAINT CK_orders_交期 CHECK (要求交期 >= 訂單日期)
);

-- 7. 訂單明細（訂單與產品的多對多關聯）
CREATE TABLE order_details (
    訂單編號   CHAR(9)       NOT NULL REFERENCES orders(訂單編號),
    產品編號   CHAR(5)       NOT NULL REFERENCES products(產品編號),
    數量       INT           NOT NULL CHECK (數量 > 0),
    成交單價   DECIMAL(10,2) NOT NULL CHECK (成交單價 >= 0),
    CONSTRAINT PK_order_details PRIMARY KEY (訂單編號, 產品編號)
);

-- 8. 出貨單（一張訂單可分批出貨）
CREATE TABLE shipments (
    出貨編號     CHAR(9)       PRIMARY KEY,
    訂單編號     CHAR(9)       NOT NULL REFERENCES orders(訂單編號),
    揀貨員編號   CHAR(4)       NULL REFERENCES staff(員工編號),
    司機編號     CHAR(4)       NULL REFERENCES staff(員工編號),
    車輛編號     CHAR(3)       NULL REFERENCES vehicles(車輛編號),
    預計出貨日   DATE          NOT NULL,
    實際出貨時間 DATETIME      NULL,
    預計到貨日   DATE          NOT NULL,
    實際到貨時間 DATETIME      NULL,
    出貨狀態編號 INT           NOT NULL REFERENCES shipment_status(狀態編號),
    出貨比例     DECIMAL(3,2)  NOT NULL DEFAULT 1.00
        CHECK (出貨比例 > 0 AND 出貨比例 <= 1),      -- 分批出貨時占訂單的比例
    備註         NVARCHAR(100) NULL,
    CONSTRAINT CK_ship_到貨晚於出貨 CHECK (實際到貨時間 IS NULL OR 實際到貨時間 >= 實際出貨時間),
    CONSTRAINT CK_ship_預計日期 CHECK (預計到貨日 >= 預計出貨日)
);

-- 常用查詢索引
CREATE INDEX IX_shipments_預計出貨日 ON shipments(預計出貨日);
CREATE INDEX IX_orders_客戶 ON orders(客戶編號);

-- 出貨總覽檢視：整合出貨單、訂單、客戶、車輛、司機與狀態
CREATE VIEW v_出貨總覽 AS
SELECT s.出貨編號, s.訂單編號, c.客戶名稱, c.區域,
       s.預計出貨日, s.實際出貨時間, s.預計到貨日, s.實際到貨時間,
       v.車牌號碼, d.姓名 AS 司機, ss.狀態名稱 AS 出貨狀態
FROM shipments s
JOIN orders o           ON s.訂單編號 = o.訂單編號
JOIN customers c        ON o.客戶編號 = c.客戶編號
JOIN shipment_status ss ON s.出貨狀態編號 = ss.狀態編號
LEFT JOIN vehicles v    ON s.車輛編號 = v.車輛編號
LEFT JOIN staff d       ON s.司機編號 = d.員工編號;
