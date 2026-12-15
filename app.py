from datetime import datetime
import os
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
import mysql.connector
from config import Config
from routes.auth import auth_bp, role_required
from routes.classes import classes_bp
from routes.questions import questions_bp
from routes.reports import reports_bp

load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = os.getenv("SECRET_KEY", "edutest-secret-key")
app.register_blueprint(auth_bp)
app.register_blueprint(questions_bp)  # url_prefix="/questions" đã khai báo trong routes/questions.py
app.register_blueprint(classes_bp)
app.register_blueprint(reports_bp)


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
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "123456"),
        database=os.getenv("DB_NAME", "edutest"),
        charset="utf8mb4",
    )


def get_table_columns(cursor, table_name):
    cursor.execute(f"SHOW COLUMNS FROM `{table_name}`")
    return {
        (row["Field"] if isinstance(row, dict) else row[0])
        for row in cursor.fetchall()
    }


def resolve_user_id(cursor, code_or_role="student"):
    clean = str(code_or_role).strip()
    if clean and clean not in ("student", "teacher", "admin"):
        cursor.execute(
            "SELECT id FROM users WHERE username = %s OR email = %s LIMIT 1",
            (clean[:50], f"{clean[:50]}@edutest.local"[:100]),
        )
        row = cursor.fetchone()
        if row:
            return row["id"] if isinstance(row, dict) else row[0]

        cursor.execute(
            """
            INSERT INTO users (username, password_hash, full_name, email, role)
            VALUES (%s, %s, %s, %s, 'student')
            """,
            (
                clean[:50],
                "default_hash",
                f"Sinh vien {clean}"[:100],
                f"{clean[:50]}@edutest.local"[:100],
            ),
        )
        return cursor.lastrowid

    cursor.execute("SELECT id FROM users ORDER BY id ASC LIMIT 1")
    row = cursor.fetchone()
    if row:
        return row["id"] if isinstance(row, dict) else row[0]

    role_val = clean if clean in ("student", "teacher", "admin") else "teacher"
    cursor.execute(
        """
        INSERT INTO users (username, password_hash, full_name, email, role)
        VALUES (%s, %s, %s, %s, %s)
        """,
        ("default_user", "default_hash", "Tai khoan mac dinh", "default@edutest.local", role_val),
    )
    return cursor.lastrowid


def get_exam_time(cursor, exam_id):
    exam_cols = get_table_columns(cursor, "exams")
    pk_col = "exam_id" if "exam_id" in exam_cols else "id"
    dur_col = "duration" if "duration" in exam_cols else "duration_minutes"
    start_expr = "`created_at`" if "created_at" in exam_cols else "NOW()"

    cursor.execute(
        f"""
        SELECT
            `{dur_col}` AS duration,
            GREATEST(
                0,
                TIMESTAMPDIFF(
                    SECOND,
                    NOW(),
                    DATE_ADD({start_expr}, INTERVAL `{dur_col}` MINUTE)
                )
            ) AS remaining_seconds
        FROM `exams`
        WHERE `{pk_col}` = %s
        """,
        (exam_id,),
    )
    return cursor.fetchone()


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
    cursor = conn.cursor(dictionary=True)

    try:
        q_cols = get_table_columns(cursor, "questions")
        q_pk = "question_id" if "question_id" in q_cols else "id"

        cursor.execute(
            f"SELECT *, `{q_pk}` AS question_id FROM `questions` ORDER BY RAND() LIMIT 10"
        )
        questions = cursor.fetchall()

        if len(questions) < 10:
            flash("Cần ít nhất 10 câu hỏi trong ngân hàng câu hỏi.")
            return redirect(url_for("home"))

        exam_cols = get_table_columns(cursor, "exams")
        creator_id = resolve_user_id(cursor, "teacher")
        now_dt = datetime.now()

        exam_data = {}
        if "title" in exam_cols:
            exam_data["title"] = exam_name
        if "exam_name" in exam_cols:
            exam_data["exam_name"] = exam_name
        if "duration" in exam_cols:
            exam_data["duration"] = duration
        if "duration_minutes" in exam_cols:
            exam_data["duration_minutes"] = duration
        if "total_questions" in exam_cols:
            exam_data["total_questions"] = len(questions)
        if "created_by" in exam_cols:
            exam_data["created_by"] = creator_id
        if "created_at" in exam_cols:
            exam_data["created_at"] = now_dt

        cols_sql = ", ".join(f"`{k}`" for k in exam_data)
        vals_sql = ", ".join(["%s"] * len(exam_data))
        cursor.execute(
            f"INSERT INTO `exams` ({cols_sql}) VALUES ({vals_sql})",
            tuple(exam_data.values()),
        )
        exam_id = cursor.lastrowid

        for index, question in enumerate(questions, start=1):
            cursor.execute(
                """
                INSERT INTO `exam_questions` (exam_id, question_id, question_order)
                VALUES (%s, %s, %s)
                """,
                (exam_id, question["question_id"], index),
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
    cursor = conn.cursor(dictionary=True)

    try:
        exam_cols = get_table_columns(cursor, "exams")
        exam_pk = "exam_id" if "exam_id" in exam_cols else "id"

        cursor.execute(
            f"SELECT *, `{exam_pk}` AS exam_id FROM `exams` WHERE `{exam_pk}` = %s",
            (exam_id,),
        )
        exam = cursor.fetchone()

        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        time_info = get_exam_time(cursor, exam_id)
        if not time_info or time_info["remaining_seconds"] <= 0:
            flash("Đề thi đã hết thời gian làm bài.")
            return redirect(url_for("home"))

        q_cols = get_table_columns(cursor, "questions")
        q_pk = "question_id" if "question_id" in q_cols else "id"

        cursor.execute(
            f"""
            SELECT
                q.`{q_pk}` AS question_id,
                q.content,
                q.option_a,
                q.option_b,
                q.option_c,
                q.option_d,
                eq.question_order
            FROM `exam_questions` eq
            JOIN `questions` q
                ON eq.question_id = q.`{q_pk}`
            WHERE eq.exam_id = %s
            ORDER BY eq.question_order
            """,
            (exam_id,),
        )
        questions = cursor.fetchall()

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
    cursor = conn.cursor(dictionary=True)

    try:
        time_info = get_exam_time(cursor, exam_id)
        if not time_info:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        if time_info["remaining_seconds"] <= 0:
            flash("Đã hết thời gian. Hệ thống không nhận bài nộp muộn.")
            return redirect(url_for("home"))

        q_cols = get_table_columns(cursor, "questions")
        q_pk = "question_id" if "question_id" in q_cols else "id"
        ans_col = "correct_answer" if "correct_answer" in q_cols else "correct_option"

        cursor.execute(
            f"""
            SELECT q.`{q_pk}` AS question_id, q.`{ans_col}` AS correct_answer
            FROM `exam_questions` eq
            JOIN `questions` q
                ON eq.question_id = q.`{q_pk}`
            WHERE eq.exam_id = %s
            """,
            (exam_id,),
        )
        questions = cursor.fetchall()

        if not questions:
            flash("Đề thi không có câu hỏi.")
            return redirect(url_for("home"))

        correct_count = 0
        for question in questions:
            selected = request.form.get(
                f"question_{question['question_id']}", ""
            ).upper()
            if selected == str(question["correct_answer"]).upper():
                correct_count += 1

        total_questions = len(questions)
        score = round(correct_count * 10 / total_questions, 2)

        sub_cols = get_table_columns(cursor, "submissions")
        db_student_id = resolve_user_id(cursor, student_id)
        now_dt = datetime.now()

        sub_data = {
            "exam_id": exam_id,
            "student_id": db_student_id,
            "score": score,
        }
        if "started_at" in sub_cols:
            sub_data["started_at"] = now_dt
        if "submitted_at" in sub_cols:
            sub_data["submitted_at"] = now_dt
        if "is_auto_submitted" in sub_cols:
            sub_data["is_auto_submitted"] = 1 if request.form.get("is_auto_submitted") == "1" else 0

        cols_sql = ", ".join(f"`{k}`" for k in sub_data)
        vals_sql = ", ".join(["%s"] * len(sub_data))
        cursor.execute(
            f"INSERT INTO `submissions` ({cols_sql}) VALUES ({vals_sql})",
            tuple(sub_data.values()),
        )
        submission_id = cursor.lastrowid

        # Lưu chi tiết từng câu trả lời (nếu bảng submission_answers tồn tại)
        try:
            ans_cols = get_table_columns(cursor, "submission_answers")
        except Exception:
            ans_cols = set()

        if {"submission_id", "question_id", "selected_option"} <= ans_cols:
            for question in questions:
                selected = request.form.get(
                    f"question_{question['question_id']}", ""
                ).upper()
                is_correct = selected == str(question["correct_answer"]).upper()
                ans_data = {
                    "submission_id": submission_id,
                    "question_id": question["question_id"],
                    "selected_option": selected if selected in ("A", "B", "C", "D") else None,
                }
                if "is_correct" in ans_cols:
                    ans_data["is_correct"] = 1 if is_correct else 0
                a_cols = ", ".join(f"`{k}`" for k in ans_data)
                a_vals = ", ".join(["%s"] * len(ans_data))
                cursor.execute(
                    f"INSERT INTO `submission_answers` ({a_cols}) VALUES ({a_vals})",
                    tuple(ans_data.values()),
                )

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


# CHẠY ỨNG DỤNG
if __name__ == "__main__":
    app.run(debug=True, port=5001)
