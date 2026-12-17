from datetime import datetime
import os
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
import pyodbc
from config import Config
from routes.auth import auth_bp, role_required
from routes.classes import classes_bp
from routes.questions import questions_bp

load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = os.getenv("SECRET_KEY", "edutest-secret-key")

app.register_blueprint(auth_bp)
app.register_blueprint(questions_bp, url_prefix="/questions")
app.register_blueprint(classes_bp)


def get_current_user():
    if "user_id" not in session:
        return None
    return {
        "id": session.get("user_id"),
        "username": session.get("username"),
        "full_name": session.get("full_name"),
        "role": session.get("role"),
    }


@app.context_processor
def inject_user():
    return {"current_user": get_current_user()}


@app.errorhandler(403)
def forbidden(_error):
    return (
        render_template(
            "base.html",
            page_heading="403 - Không có quyền truy cập",
            page_message="Tài khoản của bạn không đủ quyền để vào trang này.",
        ),
        403,
    )


def get_db_connection():
    driver = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")
    server = os.getenv("DB_SERVER", "localhost")
    database = os.getenv("DB_NAME", "edutest")
    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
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


def get_exam_time(cursor, exam_id):
    cursor.execute(
        """
        SELECT
            duration,
            CASE
                WHEN DATEDIFF(SECOND, GETDATE(), DATEADD(MINUTE, duration, created_at)) < 0
                THEN 0
                ELSE DATEDIFF(SECOND, GETDATE(), DATEADD(MINUTE, duration, created_at))
            END AS remaining_seconds
        FROM exams
        WHERE exam_id = ?
        """,
        (exam_id,),
    )
    return fetch_one_dict(cursor)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/start", methods=["POST"])
@role_required("student", "teacher", "admin")
def start_exam():
    student_id = request.form.get("student_id", "").strip()
    exam_name = request.form.get("exam_name", "Đề kiểm tra EduTest").strip() or "Đề kiểm tra EduTest"
    duration_raw = request.form.get("duration", "30")

    if not student_id.isdigit():
        flash("Mã sinh viên phải là số.")
        return redirect(url_for("home"))

    try:
        duration = int(duration_raw)
        if duration < 1 or duration > 180:
            raise ValueError
    except ValueError:
        flash("Thời gian làm bài phải từ 1 đến 180 phút.")
        return redirect(url_for("home"))

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT TOP 20 question_id FROM questions ORDER BY NEWID()"
        )
        question_rows = cursor.fetchall()

        if len(question_rows) < 20:
            flash("Cần ít nhất 20 câu hỏi trong ngân hàng câu hỏi.")
            return redirect(url_for("home"))

        cursor.execute(
            """
            INSERT INTO exams (exam_name, duration)
            OUTPUT INSERTED.exam_id
            VALUES (?, ?)
            """,
            (exam_name, duration),
        )
        exam_id = cursor.fetchone()[0]

        for index, row in enumerate(question_rows, start=1):
            cursor.execute(
                """
                INSERT INTO exam_questions (exam_id, question_id, question_order)
                VALUES (?, ?, ?)
                """,
                (exam_id, row[0], index),
            )

        conn.commit()
        return redirect(url_for("take_exam", exam_id=exam_id, student_id=student_id))

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


@app.route("/exam/<int:exam_id>")
@role_required("student", "teacher", "admin")
def take_exam(exam_id):
    student_id = request.args.get("student_id", "").strip()

    if not student_id.isdigit():
        flash("Mã sinh viên không hợp lệ.")
        return redirect(url_for("home"))

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT * FROM exams WHERE exam_id = ?",
            (exam_id,),
        )
        exam = fetch_one_dict(cursor)

        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        time_info = get_exam_time(cursor, exam_id)
        if not time_info or time_info["remaining_seconds"] <= 0:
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
            WHERE eq.exam_id = ?
            ORDER BY eq.question_order
            """,
            (exam_id,),
        )
        questions = fetch_all_dict(cursor)

        return render_template(
            "exam.html",
            exam=exam,
            questions=questions,
            student_id=student_id,
            remaining_seconds=time_info["remaining_seconds"],
        )

    finally:
        cursor.close()
        conn.close()


@app.route("/submit/<int:exam_id>", methods=["POST"])
@role_required("student", "teacher", "admin")
def submit_exam(exam_id):
    student_id = request.form.get("student_id", "").strip()

    if not student_id.isdigit():
        flash("Mã sinh viên không hợp lệ.")
        return redirect(url_for("home"))

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        time_info = get_exam_time(cursor, exam_id)
        if not time_info:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        if time_info["remaining_seconds"] <= 0:
            flash("Đã hết thời gian. Hệ thống không nhận bài nộp muộn.")
            return redirect(url_for("home"))

        cursor.execute(
            """
            SELECT q.question_id, q.correct_answer
            FROM exam_questions eq
            JOIN questions q
                ON eq.question_id = q.question_id
            WHERE eq.exam_id = ?
            """,
            (exam_id,),
        )
        questions = fetch_all_dict(cursor)

        if not questions:
            flash("Đề thi không có câu hỏi.")
            return redirect(url_for("home"))

        correct_count = 0
        for question in questions:
            selected = request.form.get(
                f"question_{question['question_id']}", ""
            ).upper()
            if selected == (question["correct_answer"] or "").upper():
                correct_count += 1

        total_questions = len(questions)
        score = round(correct_count * 10 / total_questions, 2)
        submitted_at = datetime.now()

        cursor.execute(
            """
            INSERT INTO submissions (exam_id, student_id, score, submitted_at)
            OUTPUT INSERTED.submission_id
            VALUES (?, ?, ?, ?)
            """,
            (exam_id, int(student_id), score, submitted_at),
        )
        submission_id = cursor.fetchone()[0]
        conn.commit()

        return render_template(
            "result.html",
            score=score,
            correct_count=correct_count,
            total_questions=total_questions,
            submission_id=submission_id,
        )

    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    app.run(debug=True, port=5001)