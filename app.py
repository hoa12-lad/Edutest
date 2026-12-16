import os
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
from config import Config
from db import fetch_all, fetch_one, get_db_connection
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


# Số giây bù cho độ trễ mạng khi nộp bài sát giờ
SUBMIT_GRACE_SECONDS = 15


def resolve_student_id(cursor, code):
    """Tìm (hoặc tạo) học sinh theo mã sinh viên, trả về users.id."""
    code = code[:50]
    cursor.execute("SELECT id FROM users WHERE username = ?", (code,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute(
        """
        INSERT INTO users (username, password_hash, full_name, email, role)
        OUTPUT INSERTED.id
        VALUES (?, ?, ?, ?, 'student')
        """,
        (code, "default_hash", f"Sinh vien {code}"[:100], f"{code}@edutest.local"),
    )
    return cursor.fetchone()[0]


def get_exam(cursor, exam_id):
    cursor.execute(
        """
        SELECT id AS exam_id, title, created_at,
               DATEDIFF(SECOND, GETDATE(), DATEADD(MINUTE, duration_minutes, created_at))
                   AS remaining_seconds
        FROM exams
        WHERE id = ?
        """,
        (exam_id,),
    )
    return fetch_one(cursor)


def already_submitted(cursor, exam_id, student_code):
    cursor.execute(
        """
        SELECT s.id FROM submissions s
        JOIN users u ON u.id = s.student_id
        WHERE s.exam_id = ? AND u.username = ?
        """,
        (exam_id, student_code[:50]),
    )
    return cursor.fetchone() is not None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/start", methods=["POST"])
@role_required("student", "teacher", "admin")
def start_exam():
    student_id = request.form.get("student_id", "").strip()
    exam_name = request.form.get("exam_name", "").strip()[:150] or "Đề kiểm tra EduTest"

    if not student_id.isdigit():
        flash("Mã sinh viên phải là số.")
        return redirect(url_for("home"))

    try:
        duration = int(request.form.get("duration", "30"))
        if duration < 1 or duration > 180:
            raise ValueError
    except ValueError:
        flash("Thời gian làm bài phải từ 1 đến 180 phút.")
        return redirect(url_for("home"))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT TOP 10 id FROM questions ORDER BY NEWID()")
        question_ids = [row[0] for row in cursor.fetchall()]

        if len(question_ids) < 10:
            flash("Cần ít nhất 10 câu hỏi trong ngân hàng câu hỏi.")
            return redirect(url_for("home"))

        cursor.execute(
            """
            INSERT INTO exams (title, duration_minutes, total_questions, created_by)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?)
            """,
            (exam_name, duration, len(question_ids), session["user_id"]),
        )
        exam_id = cursor.fetchone()[0]

        for order, question_id in enumerate(question_ids, start=1):
            cursor.execute(
                "INSERT INTO exam_questions (exam_id, question_id, question_order) VALUES (?, ?, ?)",
                (exam_id, question_id, order),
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
        exam = get_exam(cursor, exam_id)
        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))
        if exam["remaining_seconds"] <= 0:
            flash("Đề thi đã hết thời gian làm bài.")
            return redirect(url_for("home"))
        if already_submitted(cursor, exam_id, student_id):
            flash("Bạn đã nộp bài thi này rồi.")
            return redirect(url_for("home"))

        cursor.execute(
            """
            SELECT q.id AS question_id, q.content,
                   q.option_a, q.option_b, q.option_c, q.option_d, eq.question_order
            FROM exam_questions eq
            JOIN questions q ON eq.question_id = q.id
            WHERE eq.exam_id = ?
            ORDER BY eq.question_order
            """,
            (exam_id,),
        )
        questions = fetch_all(cursor)

        return render_template(
            "exam.html",
            exam=exam,
            questions=questions,
            student_id=student_id,
            remaining_seconds=exam["remaining_seconds"],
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
        exam = get_exam(cursor, exam_id)
        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))
        if exam["remaining_seconds"] < -SUBMIT_GRACE_SECONDS:
            flash("Đã hết thời gian. Hệ thống không nhận bài nộp muộn.")
            return redirect(url_for("home"))
        if already_submitted(cursor, exam_id, student_id):
            flash("Bạn đã nộp bài thi này rồi.")
            return redirect(url_for("home"))

        cursor.execute(
            """
            SELECT q.id AS question_id, q.correct_option
            FROM exam_questions eq
            JOIN questions q ON eq.question_id = q.id
            WHERE eq.exam_id = ?
            """,
            (exam_id,),
        )
        questions = fetch_all(cursor)
        if not questions:
            flash("Đề thi không có câu hỏi.")
            return redirect(url_for("home"))

        answers = []
        for question in questions:
            selected = request.form.get(f"question_{question['question_id']}", "").upper()
            if selected not in ("A", "B", "C", "D"):
                selected = None
            answers.append(
                (question["question_id"], selected, 1 if selected == question["correct_option"] else 0)
            )

        total_questions = len(answers)
        correct_count = sum(a[2] for a in answers)
        score = round(correct_count * 10 / total_questions, 2)

        tab_switches = request.form.get("tab_switch_count", "0")
        tab_switches = min(int(tab_switches), 1000) if tab_switches.isdecimal() else 0

        cursor.execute(
            """
            INSERT INTO submissions
                (exam_id, student_id, started_at, submitted_at, score,
                 tab_switch_count, is_auto_submitted)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, GETDATE(), ?, ?, ?)
            """,
            (
                exam_id,
                resolve_student_id(cursor, student_id),
                exam["created_at"],
                score,
                tab_switches,
                1 if request.form.get("is_auto_submitted") == "1" else 0,
            ),
        )
        submission_id = cursor.fetchone()[0]

        for question_id, selected, is_correct in answers:
            cursor.execute(
                """
                INSERT INTO submission_answers
                    (submission_id, question_id, selected_option, is_correct)
                VALUES (?, ?, ?, ?)
                """,
                (submission_id, question_id, selected, is_correct),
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
