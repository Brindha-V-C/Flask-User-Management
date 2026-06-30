-- Run this once in your MySQL client (mysql -u root -p < schema.sql)
-- or paste it into MySQL Workbench / CLI.

CREATE DATABASE IF NOT EXISTS user_management;
USE user_management;

CREATE TABLE IF NOT EXISTS users (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    email      VARCHAR(150) NOT NULL UNIQUE,
    password   VARCHAR(255) NOT NULL,   -- stores a hashed password, never plain text
    phone      VARCHAR(20),
    address    VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- No sample rows this time, since passwords need to be hashed by the app's
-- generate_password_hash() -- register through the web UI instead.
