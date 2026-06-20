-- ============================================
-- Library Book Issuance & Fine Management System
-- MySQL Schema (Updated with student passwords)
-- ============================================

CREATE DATABASE IF NOT EXISTS library_db;
USE library_db;

-- Admin table
CREATE TABLE IF NOT EXISTS admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO admins (username, password_hash, full_name)
VALUES ('admin', SHA2('admin123', 256), 'System Administrator')
ON DUPLICATE KEY UPDATE admin_id=admin_id;

-- Students table (with password)
CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_number VARCHAR(20) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(15),
    department VARCHAR(100),
    year_of_study INT,
    password_hash VARCHAR(255) DEFAULT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Books table
CREATE TABLE IF NOT EXISTS books (
    book_id INT AUTO_INCREMENT PRIMARY KEY,
    isbn VARCHAR(20) UNIQUE,
    title VARCHAR(255) NOT NULL,
    author VARCHAR(150),
    publisher VARCHAR(150),
    year_published YEAR,
    genre VARCHAR(100),
    total_copies INT DEFAULT 1,
    available_copies INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Transactions table
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    book_id INT NOT NULL,
    issued_date DATE NOT NULL,
    due_date DATE NOT NULL,
    returned_date DATE,
    fine_amount DECIMAL(10,2) DEFAULT 0.00,
    fine_paid BOOLEAN DEFAULT FALSE,
    status ENUM('issued', 'returned', 'overdue') DEFAULT 'issued',
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE RESTRICT,
    FOREIGN KEY (book_id) REFERENCES books(book_id) ON DELETE RESTRICT
);

-- Fine rate config
CREATE TABLE IF NOT EXISTS fine_config (
    config_id INT AUTO_INCREMENT PRIMARY KEY,
    fine_per_day DECIMAL(10,2) DEFAULT 2.00,
    max_borrow_days INT DEFAULT 14,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

INSERT INTO fine_config (fine_per_day, max_borrow_days)
VALUES (2.00, 14)
ON DUPLICATE KEY UPDATE config_id=config_id;

-- Sample books
INSERT INTO books (isbn, title, author, publisher, year_published, genre, total_copies, available_copies) VALUES
('978-0-13-110362-7', 'The C Programming Language', 'Brian W. Kernighan', 'Prentice Hall', 1988, 'Computer Science', 3, 3),
('978-0-13-468599-1', 'Clean Code', 'Robert C. Martin', 'Prentice Hall', 2008, 'Computer Science', 2, 2),
('978-0-201-63361-0', 'Design Patterns', 'Gang of Four', 'Addison-Wesley', 1994, 'Computer Science', 2, 2),
('978-0-13-235088-4', 'Introduction to Algorithms', 'CLRS', 'MIT Press', 2009, 'Computer Science', 4, 4),
('978-0-06-112008-4', 'To Kill a Mockingbird', 'Harper Lee', 'HarperCollins', 1960, 'Fiction', 2, 2)
ON DUPLICATE KEY UPDATE book_id=book_id;

-- Sample students (password = roll number for all sample students)
INSERT INTO students (roll_number, full_name, email, phone, department, year_of_study, password_hash) VALUES
('CS001', 'Aarav Kumar', 'aarav@college.edu', '9876543210', 'Computer Science', 2, SHA2('CS001', 256)),
('CS002', 'Priya Sharma', 'priya@college.edu', '9876543211', 'Computer Science', 3, SHA2('CS002', 256)),
('EC001', 'Rohit Verma', 'rohit@college.edu', '9876543212', 'Electronics', 1, SHA2('EC001', 256))
ON DUPLICATE KEY UPDATE student_id=student_id;
