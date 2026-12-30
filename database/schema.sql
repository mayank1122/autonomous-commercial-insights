
CREATE TABLE stores (
    store_id VARCHAR(10) PRIMARY KEY,
    store_name VARCHAR(100),
    city VARCHAR(50)
);

CREATE TABLE products (
    product_id VARCHAR(10) PRIMARY KEY,
    product_name VARCHAR(100),
    category VARCHAR(50),
    regular_price DECIMAL(10,2),
    unit_cost DECIMAL(10,2)
);

CREATE TABLE transactions_raw (
    raw_row_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    line_id VARCHAR(20),
    order_id VARCHAR(20),
    transaction_date DATE,
    customer_id VARCHAR(20),
    store_id VARCHAR(10),
    product_id VARCHAR(10),
    category VARCHAR(50),
    quantity INT,
    selling_price DECIMAL(10,2),
    unit_cost DECIMAL(10,2),
    revenue DECIMAL(12,2),
    INDEX idx_date (transaction_date),
    INDEX idx_store (store_id),
    INDEX idx_customer (customer_id),
    INDEX idx_order (order_id),
    INDEX idx_product (product_id),
    INDEX idx_line (line_id)
);

CREATE TABLE inventory_daily (
    `date` DATE,
    store_id VARCHAR(10),
    product_id VARCHAR(10),
    in_stock TINYINT,
    PRIMARY KEY (`date`, store_id, product_id)
);

CREATE TABLE store_traffic (
    `date` DATE,
    store_id VARCHAR(10),
    visitors INT,
    orders INT,
    PRIMARY KEY (`date`, store_id)
);

