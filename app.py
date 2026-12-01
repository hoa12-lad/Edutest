import os
from flask import Flask, render_template, request, redirect, url_for, flash
<<<<<<< HEAD
import mysql.connector
=======
import pyodbc
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
from dotenv import load_dotenv
from config import Config
from routes.auth import auth_bp
from routes.questions import questions_bp

load_dotenv()

load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = os.getenv("SECRET_KEY", "edutest-secret-key")

app.register_blueprint(auth_bp)
app.register_blueprint(questions_bp)


<<<<<<< HEAD
# KẾT NỐI MYSQL
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3307")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "edutest")
    )
=======
def get_db_connection():
    conn_str = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=localhost;"
        "DATABASE=edutest;"
        "Trusted_Connection=yes;"
    )
    return pyodbc.connect(conn_str)


def fetch_all_dict(cursor):
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def fetch_one_dict(cursor):
    row = cursor.fetchone()
    if row is None:
        return None
    columns = [col[0] for col in cursor.description]
    return dict(zip(columns, row))
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba


# KIỂM TRA THỜI GIAN CÒN LẠI
def get_exam_time(cursor, exam_id):
    cursor.execute(
        """
        SELECT
            duration,
<<<<<<< HEAD
            GREATEST(
                0,
                TIMESTAMPDIFF(
                    SECOND,
                    NOW(),
                    DATE_ADD(created_at, INTERVAL duration MINUTE)
                )
            ) AS remaining_seconds
        FROM exams
        WHERE exam_id = %s
        """,
        (exam_id,)
    )
    return cursor.fetchone()
=======
            CASE
                WHEN DATEDIFF(SECOND, GETDATE(), DATEADD(MINUTE, duration, created_at)) < 0
                THEN 0
                ELSE DATEDIFF(SECOND, GETDATE(), DATEADD(MINUTE, duration, created_at))
            END AS remaining_seconds
        FROM exams
        WHERE exam_id = ?
        """,
        (exam_id,)
    )
    return fetch_one_dict(cursor)
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba


# TRANG CHỦ
@app.route("/")
def home():
    return render_template("index.html")


# TẠO ĐỀ THI NGẪU NHIÊN
@app.route("/start", methods=["POST"])
def start_exam():
    student_id = request.form.get("student_id", "").strip()
    exam_name = request.form.get(
        "exam_name", "Đề kiểm tra EduTest"
    ).strip()
    duration = request.form.get("duration", "30")

    if not student_id.isdigit():
        flash("Mã sinh viên phải là số.")
        return redirect(url_for("home"))

    try:
        duration = int(duration)
        if duration < 1 or duration > 180:
            raise ValueError
    except ValueError:
        flash("Thời gian làm bài phải từ 1 đến 180 phút.")
        return redirect(url_for("home"))

    conn = get_db_connection()
<<<<<<< HEAD
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM questions ORDER BY RAND() LIMIT 10"
        )
        questions = cursor.fetchall()

        if len(questions) < 10:
=======
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT TOP 10 question_id FROM questions ORDER BY NEWID()"
        )
        question_rows = cursor.fetchall()

        if len(question_rows) < 10:
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
            flash("Cần ít nhất 10 câu hỏi trong ngân hàng câu hỏi.")
            return redirect(url_for("home"))

        cursor.execute(
            """
            INSERT INTO exams (exam_name, duration)
<<<<<<< HEAD
            VALUES (%s, %s)
=======
            OUTPUT INSERTED.exam_id
            VALUES (?, ?)
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
            """,
            (exam_name, duration)
        )

<<<<<<< HEAD
        exam_id = cursor.lastrowid

        for index, question in enumerate(questions, start=1):
=======
        exam_id = cursor.fetchone()[0]

        for index, row in enumerate(question_rows, start=1):
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
            cursor.execute(
                """
                INSERT INTO exam_questions
                (exam_id, question_id, question_order)
<<<<<<< HEAD
                VALUES (%s, %s, %s)
                """,
                (exam_id, question["question_id"], index)
=======
                VALUES (?, ?, ?)
                """,
                (exam_id, row[0], index)
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
            )

        conn.commit()

        return redirect(
            url_for(
                "take_exam",
                exam_id=exam_id,
                student_id=student_id
            )
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


# GIAO DIỆN LÀM BÀI
@app.route("/exam/<int:exam_id>")
def take_exam(exam_id):
    student_id = request.args.get("student_id", "").strip()

    if not student_id.isdigit():
        flash("Mã sinh viên không hợp lệ.")
        return redirect(url_for("home"))

    conn = get_db_connection()
<<<<<<< HEAD
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM exams WHERE exam_id = %s",
            (exam_id,)
        )
        exam = cursor.fetchone()
=======
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT * FROM exams WHERE exam_id = ?",
            (exam_id,)
        )
        exam = fetch_one_dict(cursor)
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba

        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        time_info = get_exam_time(cursor, exam_id)

<<<<<<< HEAD
        if time_info["remaining_seconds"] <= 0:
=======
        if not time_info or time_info["remaining_seconds"] <= 0:
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
            flash("Đề thi đã hết thời gian làm bài.")
            return redirect(url_for("home"))

        cursor.execute(
            """
            SELECT
                q.question_id,
                q.content,
                q.option_a,
                q.option_b,
                q.option_c,
                q.option_d,
                eq.question_order
            FROM exam_questions eq
            JOIN questions q
                ON eq.question_id = q.question_id
<<<<<<< HEAD
            WHERE eq.exam_id = %s
=======
            WHERE eq.exam_id = ?
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
            ORDER BY eq.question_order
            """,
            (exam_id,)
        )

<<<<<<< HEAD
        questions = cursor.fetchall()
=======
        questions = fetch_all_dict(cursor)
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba

        return render_template(
            "exam.html",
            exam=exam,
            questions=questions,
            student_id=student_id,
            remaining_seconds=time_info["remaining_seconds"]
        )

    finally:
        cursor.close()
        conn.close()


# NỘP BÀI VÀ CHẤM ĐIỂM
@app.route("/submit/<int:exam_id>", methods=["POST"])
def submit_exam(exam_id):
    student_id = request.form.get("student_id", "").strip()

    if not student_id.isdigit():
        flash("Mã sinh viên không hợp lệ.")
        return redirect(url_for("home"))

    conn = get_db_connection()
<<<<<<< HEAD
    cursor = conn.cursor(dictionary=True)

    try:
        # KIỂM TRA ĐỀ THI VÀ THỜI GIAN
=======
    cursor = conn.cursor()

    try:
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
        time_info = get_exam_time(cursor, exam_id)

        if not time_info:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        if time_info["remaining_seconds"] <= 0:
            flash("Đã hết thời gian. Hệ thống không nhận bài nộp muộn.")
            return redirect(url_for("home"))

<<<<<<< HEAD
        # LẤY ĐÁP ÁN ĐÚNG
=======
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
        cursor.execute(
            """
            SELECT q.question_id, q.correct_answer
            FROM exam_questions eq
            JOIN questions q
                ON eq.question_id = q.question_id
<<<<<<< HEAD
            WHERE eq.exam_id = %s
=======
            WHERE eq.exam_id = ?
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
            """,
            (exam_id,)
        )

<<<<<<< HEAD
        questions = cursor.fetchall()
=======
        questions = fetch_all_dict(cursor)
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba

        if not questions:
            flash("Đề thi không có câu hỏi.")
            return redirect(url_for("home"))

<<<<<<< HEAD
        # CHẤM ĐIỂM
=======
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
        correct_count = 0

        for question in questions:
            selected = request.form.get(
                f"question_{question['question_id']}", ""
            ).upper()

<<<<<<< HEAD
            if selected == question["correct_answer"].upper():
                correct_count += 1

        total_questions = len(questions)

        score = round(
            correct_count * 10 / total_questions, 2
        )

        # LƯU KẾT QUẢ
=======
            if selected == (question["correct_answer"] or "").upper():
                correct_count += 1

        total_questions = len(questions)
        score = round(correct_count * 10 / total_questions, 2)

>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
        cursor.execute(
            """
            INSERT INTO submissions
            (exam_id, student_id, score)
<<<<<<< HEAD
            VALUES (%s, %s, %s)
=======
            OUTPUT INSERTED.submission_id
            VALUES (?, ?, ?)
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
            """,
            (exam_id, int(student_id), score)
        )

<<<<<<< HEAD
        submission_id = cursor.lastrowid
=======
        submission_id = cursor.fetchone()[0]
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
        conn.commit()

        return render_template(
            "result.html",
            score=score,
            correct_count=correct_count,
            total_questions=total_questions,
            submission_id=submission_id
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


# CHẠY ỨNG DỤNG
if __name__ == "__main__":
<<<<<<< HEAD
    app.run(debug=True)
=======
    app.run(debug=True, port=5001)
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
