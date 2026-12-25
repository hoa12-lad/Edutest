from datetime import datetime
import os
from dotenv import load_dotenv
from flask import (
    Flask, flash, jsonify, redirect, render_template,
    request, session, url_for
)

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
app.register_blueprint(questions_bp)
app.register_blueprint(classes_bp)
app.register_blueprint(reports_bp)

SUBMIT_GRACE_SECONDS = 15


def allow_retake_enabled():
    return os.getenv("ALLOW_RETAKE", "0") == "1"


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


def get_exam(cursor, exam_id):
    cursor.execute(
        """
        SELECT
            id,
            id AS exam_id,
            title,
            duration_minutes,
            (
                SELECT COUNT(*)
                FROM exam_questions eq
                WHERE eq.exam_id = exams.id
            ) AS total_questions,
            created_at
        FROM exams
        WHERE id = ?
        """,
        (exam_id,),
    )
    return fetch_one(cursor)


def get_exam_questions(cursor, exam_id):
    cursor.execute(
        """
        SELECT
            q.id AS question_id,
            q.content,
            q.option_a,
            q.option_b,
            q.option_c,
            q.option_d,
            q.correct_option,
            eq.question_order
        FROM exam_questions eq
        JOIN questions q
            ON q.id = eq.question_id
        WHERE eq.exam_id = ?
        ORDER BY eq.question_order, q.id
        """,
        (exam_id,),
    )
    return fetch_all(cursor)


def get_submission(cursor, exam_id, student_id):
    cursor.execute(
        """
        SELECT TOP 1
            s.id,
            s.started_at,
            s.submitted_at,
            ISNULL(s.tab_switch_count, 0) AS tab_switch_count,
            DATEDIFF(
                SECOND,
                GETDATE(),
                DATEADD(MINUTE, e.duration_minutes, s.started_at)
            ) AS remaining_seconds
        FROM submissions s
        JOIN exams e ON e.id = s.exam_id
        WHERE s.exam_id = ?
          AND s.student_id = ?
          AND s.submitted_at IS NULL
        ORDER BY s.id DESC
        """,
        (exam_id, student_id),
    )
    return fetch_one(cursor)


def already_submitted(cursor, exam_id, student_id):
    cursor.execute(
        """
        SELECT TOP 1 id
        FROM submissions
        WHERE exam_id = ?
          AND student_id = ?
          AND submitted_at IS NOT NULL
        """,
        (exam_id, student_id),
    )
    return cursor.fetchone() is not None


def get_saved_answers(cursor, submission_id):
    try:
        cursor.execute(
            """
            SELECT question_id, selected_option
            FROM submission_answers
            WHERE submission_id = ?
            """,
            (submission_id,),
        )
        rows = fetch_all(cursor)
        return {row["question_id"]: row["selected_option"] for row in rows}
    except Exception:
        return {}


def save_answer(cursor, submission_id, question_id, selected, is_correct):
    try:
        cursor.execute(
            """
            SELECT id
            FROM submission_answers
            WHERE submission_id = ? AND question_id = ?
            """,
            (submission_id, question_id),
        )
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                """
                UPDATE submission_answers
                SET selected_option = ?, is_correct = ?
                WHERE submission_id = ? AND question_id = ?
                """,
                (selected, is_correct, submission_id, question_id),
            )
        else:
            cursor.execute(
                """
                INSERT INTO submission_answers
                    (submission_id, question_id, selected_option, is_correct)
                VALUES (?, ?, ?, ?)
                """,
                (submission_id, question_id, selected, is_correct),
            )
    except Exception:
        pass


def parse_tab_count(value):
    try:
        return max(0, min(int(value), 1000))
    except (TypeError, ValueError):
        return 0


def finalize_submission(
    cursor,
    submission,
    questions,
    form_data=None,
    is_auto=False,
    tab_switch_count=0,
):
    form_data = form_data or {}
    submission_id = submission["id"]
    saved_answers = get_saved_answers(cursor, submission_id)

    correct_count = 0
    wrong_count = 0
    blank_count = 0

    for question in questions:
        qid = question["question_id"]
        field_name = f"question_{qid}"
        selected = (
            form_data.get(field_name, "").strip().upper()
            if field_name in form_data
            else (saved_answers.get(qid) or "")
        )
        if selected not in ("A", "B", "C", "D"):
            selected = None

        correct_option = (question["correct_option"] or "").strip().upper()
        is_correct = 1 if selected and selected == correct_option else 0

        if is_correct:
            correct_count += 1
        elif selected is None:
            blank_count += 1
        else:
            wrong_count += 1

        save_answer(cursor, submission_id, qid, selected, is_correct)

    total_questions = len(questions)
    score = round(correct_count * 10 / total_questions, 2) if total_questions else 0
    tab_switch_count = max(
        parse_tab_count(submission.get("tab_switch_count")),
        parse_tab_count(tab_switch_count),
    )

    cursor.execute(
        """
        UPDATE submissions
        SET
            submitted_at = ?,
            score = ?,
            tab_switch_count = ?,
            is_auto_submitted = ?
        WHERE id = ?
          AND submitted_at IS NULL
        """,
        (datetime.now(), score, tab_switch_count, 1 if is_auto else 0, submission_id),
    )

    if cursor.rowcount != 1:
        raise RuntimeError("Lượt thi đã được nộp trước đó.")

    return {
        "score": score,
        "correct_count": correct_count,
        "wrong_count": wrong_count,
        "blank_count": blank_count,
        "total_questions": total_questions,
        "submission_id": submission_id,
    }


def resolve_exam_id(cursor, form):
    raw_exam_id = (form.get("exam_id") or form.get("id") or "").strip()
    if raw_exam_id.isdigit():
        return int(raw_exam_id)

    exam_name = (form.get("exam_name") or "").strip()
    duration = (form.get("duration") or "").strip()
    if not exam_name:
        return None

    if duration.isdigit():
        cursor.execute(
            """
            SELECT TOP 1 id
            FROM exams
            WHERE title = ? AND duration_minutes = ?
            ORDER BY id DESC
            """,
            (exam_name, int(duration)),
        )
    else:
        cursor.execute(
            """
            SELECT TOP 1 id
            FROM exams
            WHERE title = ?
            ORDER BY id DESC
            """,
            (exam_name,),
        )
    row = fetch_one(cursor)
    return row["id"] if row else None


@app.route("/")
@role_required("student", "teacher", "admin")
def home():
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT
                id,
                id AS exam_id,
                title,
                duration_minutes,
                (
                    SELECT COUNT(*)
                    FROM exam_questions eq
                    WHERE eq.exam_id = exams.id
                ) AS total_questions
            FROM exams
            ORDER BY created_at DESC
            """
        )
        exams = fetch_all(cursor)
        return render_template("index.html", exams=exams)
    finally:
        cursor.close()
        conn.close()


@app.route("/start", methods=["POST"])
@role_required("student")
def start_exam():
    student_id = session.get("user_id")
    if not student_id:
        flash("Vui lòng đăng nhập lại.")
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        exam_id = resolve_exam_id(cursor, request.form)
        if not exam_id:
            flash("Vui lòng chọn đề thi.")
            return redirect(url_for("home"))

        exam = get_exam(cursor, exam_id)
        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))
        if not get_exam_questions(cursor, exam_id):
            flash("Đề thi chưa có câu hỏi.")
            return redirect(url_for("home"))
        if not allow_retake_enabled() and already_submitted(cursor, exam_id, student_id):
            flash("Bạn đã nộp đề thi này rồi.")
            return redirect(url_for("home"))

        if not get_submission(cursor, exam_id, student_id):
            cursor.execute(
                """
                INSERT INTO submissions
                    (exam_id, student_id, started_at, score, tab_switch_count, is_auto_submitted)
                VALUES (?, ?, GETDATE(), 0, 0, 0)
                """,
                (exam_id, student_id),
            )
            conn.commit()

        return redirect(url_for("take_exam", exam_id=exam_id))
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


@app.route("/exam/<int:exam_id>")
@role_required("student")
def take_exam(exam_id):
    student_id = session.get("user_id")
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        exam = get_exam(cursor, exam_id)
        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))
        if not allow_retake_enabled() and already_submitted(cursor, exam_id, student_id):
            flash("Bạn đã nộp bài thi này rồi.")
            return redirect(url_for("home"))

        submission = get_submission(cursor, exam_id, student_id)
        if not submission:
            flash("Bạn chưa bắt đầu bài thi.")
            return redirect(url_for("home"))

        questions = get_exam_questions(cursor, exam_id)
        if not questions:
            flash("Đề thi không có câu hỏi.")
            return redirect(url_for("home"))

        if submission["remaining_seconds"] <= 0:
            result = finalize_submission(
                cursor,
                submission,
                questions,
                is_auto=True,
                tab_switch_count=submission.get("tab_switch_count", 0),
            )
            conn.commit()
            return render_template("result.html", **result)

        saved_answers = get_saved_answers(cursor, submission["id"])
        return render_template(
            "exam.html",
            exam=exam,
            questions=questions,
            student_id=student_id,
            remaining_seconds=submission["remaining_seconds"],
            submission_id=submission["id"],
            saved_answers=saved_answers,
        )
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


@app.route("/save-answer/<int:exam_id>", methods=["POST"])
@role_required("student")
def save_exam_answer(exam_id):
    student_id = session.get("user_id")
    data = request.get_json(silent=True) or {}
    question_id = data.get("question_id")
    selected = (data.get("selected_option") or "").strip().upper()
    tab_count = parse_tab_count(data.get("tab_switch_count", 0))

    if not str(question_id).isdigit() or selected not in ("A", "B", "C", "D", ""):
        return jsonify({"success": False, "message": "Dữ liệu không hợp lệ."}), 400

    question_id = int(question_id)
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        submission = get_submission(cursor, exam_id, student_id)
        if not submission or submission["remaining_seconds"] <= 0:
            return jsonify({"success": False, "message": "Lượt thi không hợp lệ hoặc đã hết giờ."}), 403

        cursor.execute(
            """
            SELECT q.correct_option
            FROM exam_questions eq
            JOIN questions q ON q.id = eq.question_id
            WHERE eq.exam_id = ? AND q.id = ?
            """,
            (exam_id, question_id),
        )
        question = fetch_one(cursor)
        if not question:
            return jsonify({"success": False, "message": "Câu hỏi không thuộc đề thi."}), 400

        correct_option = (question["correct_option"] or "").strip().upper()
        is_correct = 1 if selected and selected == correct_option else 0
        save_answer(cursor, submission["id"], question_id, selected or None, is_correct)

        cursor.execute(
            """
            UPDATE submissions
            SET tab_switch_count = CASE WHEN ISNULL(tab_switch_count, 0) < ? THEN ? ELSE tab_switch_count END
            WHERE id = ? AND submitted_at IS NULL
            """,
            (tab_count, tab_count, submission["id"]),
        )
        conn.commit()
        return jsonify({"success": True, "message": "Đã lưu đáp án."})
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


@app.route("/submit/<int:exam_id>", methods=["POST"])
@role_required("student")
def submit_exam(exam_id):
    student_id = session.get("user_id")
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        exam = get_exam(cursor, exam_id)
        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))
        if not allow_retake_enabled() and already_submitted(cursor, exam_id, student_id):
            flash("Bài thi đã được nộp trước đó.")
            return redirect(url_for("home"))

        submission = get_submission(cursor, exam_id, student_id)
        if not submission:
            flash("Không tìm thấy lượt làm bài.")
            return redirect(url_for("home"))

        questions = get_exam_questions(cursor, exam_id)
        if not questions:
            flash("Đề thi không có câu hỏi.")
            return redirect(url_for("home"))

        tab_switches = parse_tab_count(request.form.get("tab_switch_count", 0))
        expired = submission["remaining_seconds"] <= 0
        auto_flag = request.form.get("is_auto_submitted") == "1"

        result = finalize_submission(
            cursor,
            submission,
            questions,
            form_data=request.form,
            is_auto=(auto_flag or expired),
            tab_switch_count=tab_switches,
        )
        conn.commit()
        return render_template("result.html", **result)
    except RuntimeError:
        conn.rollback()
        flash("Bài thi đã được nộp trước đó.")
        return redirect(url_for("home"))
    except Exception:
        conn.rollback()
        flash("Có lỗi xảy ra khi nộp bài. Vui lòng thử lại.")
        return redirect(url_for("home"))
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    app.run(debug=True, port=5001)