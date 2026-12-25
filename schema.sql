-- EduTest: schema cho Microsoft SQL Server. Chạy trên database trống.
IF DB_ID(N'edutest') IS NULL CREATE DATABASE edutest;
GO
USE edutest;
GO

CREATE TABLE users (
    id INT IDENTITY(1,1) PRIMARY KEY,
    username NVARCHAR(50) NOT NULL UNIQUE,
    password_hash NVARCHAR(255) NOT NULL,
    full_name NVARCHAR(100) NOT NULL,
    email NVARCHAR(100) NOT NULL UNIQUE,
    role NVARCHAR(10) NOT NULL DEFAULT 'student' CHECK (role IN ('admin','teacher','student')),
    status NVARCHAR(10) NOT NULL DEFAULT 'active' CHECK (status IN ('active','locked')),
    created_at DATETIME NOT NULL DEFAULT GETDATE()
);

CREATE TABLE classes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    class_code NVARCHAR(20) NOT NULL UNIQUE,
    class_name NVARCHAR(100) NOT NULL,
    teacher_id INT NOT NULL REFERENCES users(id),
    created_at DATETIME NOT NULL DEFAULT GETDATE()
);

CREATE TABLE class_members (
    id INT IDENTITY(1,1) PRIMARY KEY,
    class_id INT NOT NULL REFERENCES classes(id) ON DELETE CASCADE,
    student_id INT NOT NULL REFERENCES users(id),
    status NVARCHAR(10) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected')),
    joined_at DATETIME NOT NULL DEFAULT GETDATE(),
    UNIQUE (class_id, student_id)
);

CREATE TABLE questions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    topic NVARCHAR(100) NOT NULL,
    difficulty NVARCHAR(10) NOT NULL DEFAULT 'medium' CHECK (difficulty IN ('easy','medium','hard')),
    content NVARCHAR(MAX) NOT NULL,
    option_a NVARCHAR(MAX) NOT NULL,
    option_b NVARCHAR(MAX) NOT NULL,
    option_c NVARCHAR(MAX) NOT NULL,
    option_d NVARCHAR(MAX) NOT NULL,
    correct_option CHAR(1) NOT NULL CHECK (correct_option IN ('A','B','C','D')),
    created_by INT NOT NULL REFERENCES users(id),
    created_at DATETIME NOT NULL DEFAULT GETDATE()
);

CREATE TABLE exams (
    id INT IDENTITY(1,1) PRIMARY KEY,
    title NVARCHAR(150) NOT NULL,
    duration_minutes INT NOT NULL DEFAULT 45,
    total_questions INT NOT NULL,
    created_by INT NOT NULL REFERENCES users(id),
    created_at DATETIME NOT NULL DEFAULT GETDATE()
);

CREATE TABLE exam_questions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    exam_id INT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    question_id INT NOT NULL REFERENCES questions(id),
    question_order INT NOT NULL
);

CREATE TABLE exam_sessions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    exam_id INT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    class_id INT NULL REFERENCES classes(id) ON DELETE SET NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    status NVARCHAR(10) NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled','ongoing','closed')),
    CONSTRAINT CK_exam_sessions_time CHECK (end_time > start_time)
);

CREATE INDEX IX_exam_sessions_class_time ON exam_sessions (class_id, start_time, end_time);

CREATE TABLE submissions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    session_id INT NULL REFERENCES exam_sessions(id),
    exam_id INT NOT NULL REFERENCES exams(id),
    student_id INT NOT NULL REFERENCES users(id),
    started_at DATETIME NOT NULL,
    submitted_at DATETIME NULL,
    score DECIMAL(4,2) NOT NULL DEFAULT 0,
    tab_switch_count INT NOT NULL DEFAULT 0,
    is_auto_submitted BIT NOT NULL DEFAULT 0,
    UNIQUE (exam_id, student_id)
);

CREATE TABLE submission_answers (
    id INT IDENTITY(1,1) PRIMARY KEY,
    submission_id INT NOT NULL REFERENCES submissions(id) ON DELETE CASCADE,
    question_id INT NOT NULL REFERENCES questions(id),
    selected_option CHAR(1) NULL CHECK (selected_option IN ('A','B','C','D')),
    is_correct BIT NOT NULL DEFAULT 0
);
GO
