-- FoodoraHub Database Schema
-- Run: mysql -u root -p < database/schema.sql

CREATE DATABASE IF NOT EXISTS foodorahub CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE foodorahub;

-- Users table
CREATE TABLE IF NOT EXISTS Users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('CUSTOMER','VENDOR','ADMIN') NOT NULL DEFAULT 'CUSTOMER',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Vendors table
CREATE TABLE IF NOT EXISTS Vendors (
    vendor_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    till_number VARCHAR(50) NOT NULL,
    commission_paid BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- FoodItems table
CREATE TABLE IF NOT EXISTS FoodItems (
    food_id INT AUTO_INCREMENT PRIMARY KEY,
    vendor_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    category ENUM('Breakfast','Lunch','Dinner','Drinks') NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    image_path VARCHAR(255) DEFAULT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (vendor_id) REFERENCES Vendors(vendor_id) ON DELETE CASCADE
);

-- Orders table
CREATE TABLE IF NOT EXISTS Orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    vendor_id INT NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    status ENUM('Pending','Paid via M-Pesa','Shipped','Delivered') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES Users(user_id),
    FOREIGN KEY (vendor_id) REFERENCES Vendors(vendor_id)
);

-- OrderItems table (junction)
CREATE TABLE IF NOT EXISTS OrderItems (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    food_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (food_id) REFERENCES FoodItems(food_id)
);

-- Payments table
CREATE TABLE IF NOT EXISTS Payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL UNIQUE,
    method ENUM('M-Pesa','Card') NOT NULL DEFAULT 'M-Pesa',
    amount DECIMAL(10,2) NOT NULL,
    status ENUM('Paid','Failed') NOT NULL DEFAULT 'Failed',
    mpesa_code VARCHAR(50) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE
);

-- Ratings table
CREATE TABLE IF NOT EXISTS Ratings (
    rating_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    vendor_id INT NOT NULL,
    food_id INT NOT NULL,
    stars TINYINT NOT NULL CHECK (stars BETWEEN 1 AND 5),
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES Users(user_id),
    FOREIGN KEY (vendor_id) REFERENCES Vendors(vendor_id),
    FOREIGN KEY (food_id) REFERENCES FoodItems(food_id),
    UNIQUE KEY unique_rating (customer_id, food_id)
);

-- Seed: Default Admin (password: admin123)
INSERT INTO Users (name, email, password, role) VALUES
('Admin', 'admin@foodorahub.co.ke', 'admin123', 'ADMIN')
ON DUPLICATE KEY UPDATE name=name;

-- Seed: Demo Vendor (password: vendor123)
INSERT INTO Vendors (name, email, password, till_number) VALUES
('Mama Njeri Kitchen', 'mama@foodorahub.co.ke', 'vendor123', '5551234')
ON DUPLICATE KEY UPDATE name=name;

-- Seed: Demo Customer (password: customer123)
INSERT INTO Users (name, email, password, role) VALUES
('Demo Customer', 'customer@foodorahub.co.ke', 'customer123', 'CUSTOMER')
ON DUPLICATE KEY UPDATE name=name;

-- Seed: Demo Food Items (vendor_id=1)
INSERT INTO FoodItems (vendor_id, name, category, price) VALUES
(1, 'Mandazi & Chai', 'Breakfast', 80.00),
(1, 'Ugali na Sukuma Wiki', 'Lunch', 150.00),
(1, 'Nyama Choma', 'Dinner', 450.00),
(1, 'Pilau', 'Lunch', 250.00),
(1, 'Maharagwe na Rice', 'Dinner', 200.00),
(1, 'Fresh Mango Juice', 'Drinks', 120.00),
(1, 'Githeri', 'Lunch', 130.00),
(1, 'Chapati na Beans', 'Breakfast', 100.00)
ON DUPLICATE KEY UPDATE name=name;
