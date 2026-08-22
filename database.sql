CREATE DATABASE flask_job_portal;

USE flask_job_portal;

-- ---------------- USERS TABLE ----------------
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(120) UNIQUE,
    password VARCHAR(200),
    headline VARCHAR(200),
    location VARCHAR(150),
    phone VARCHAR(20),
    skills TEXT,
    bio TEXT,
    profile_image VARCHAR(255)
);

-- ---------------- SAVED JOBS TABLE ----------------
CREATE TABLE saved_jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    title VARCHAR(255),
    company VARCHAR(255),
    link TEXT,
    saved_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id) 
    ON DELETE CASCADE
);

-- ---------------- APPLY HISTORY TABLE ----------------
CREATE TABLE apply_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    title VARCHAR(255),
    company VARCHAR(255),
    link TEXT,
    applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id) 
    ON DELETE CASCADE
);