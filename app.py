
import os
from dotenv import load_dotenv
from flask import (
    Flask, flash, redirect, render_template,
    request, session, url_for, jsonify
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
            id AS exam_id,
            title,
            duration_minutes,
            total_questions,
            created_at
        FROM exams
        WHERE id = ?
        """,
        (exam_id,)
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
        (exam_id,)
    )
    return fetch_all(cursor)


def get_submission(cursor, exam_id, student_id):
    cursor.execute(
        """
        SELECT
            s.id,
            s.started_at,
            s.submitted_at,
            s.tab_switch_count,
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
        (exam_id, student_id)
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
        (exam_id, student_id)
    )
    return cursor.fetchone() is not None


def get_saved_answers(cursor, submission_id):
    cursor.execute(
        """
        SELECT question_id, selected_option
        FROM submission_answers
        WHERE submission_id = ?
        """,
        (submission_id,)
    )

    rows = fetch_all(cursor)
    return {
        row["question_id"]: row["selected_option"]
        for row in rows
    }


def save_answer(cursor, submission_id, question_id, selected, is_correct):
    cursor.execute(
        """
        SELECT id
        FROM submission_answers
        WHERE submission_id = ?
          AND question_id = ?
        """,
        (submission_id, question_id)
    )

    existing = cursor.fetchone()

    if existing:
        cursor.execute(
            """
            UPDATE submission_answers
            SET selected_option = ?, is_correct = ?
            WHERE submission_id = ?
              AND question_id = ?
            """,
            (selected, is_correct, submission_id, question_id)
        )
    else:
        cursor.execute(
            """
            INSERT INTO submission_answers
                (submission_id, question_id, selected_option, is_correct)
            VALUES (?, ?, ?, ?)
            """,
            (submission_id, question_id, selected, is_correct)
        )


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
    tab_switch_count=0
):
    """
    Chấm điểm ở máy chủ và hoàn tất lượt thi.
    Đáp án đã tự lưu được dùng nếu form không gửi đáp án.
    """
    form_data = form_data or {}
    submission_id = submission["id"]

    saved_answers = get_saved_answers(cursor, submission_id)

    correct_count = 0
    wrong_count = 0
    blank_count = 0

    for question in questions:
        question_id = question["question_id"]
        field_name = f"question_{question_id}"

        if field_name in form_data:
            selected = form_data.get(field_name, "").strip().upper()
        else:
            selected = saved_answers.get(question_id) or ""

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

        save_answer(
            cursor,
            submission_id,
            question_id,
            selected,
            is_correct
        )

    total_questions = len(questions)
    score = (
        round(correct_count * 10 / total_questions, 2)
        if total_questions > 0 else 0
    )

    tab_switch_count = max(
        parse_tab_count(submission.get("tab_switch_count")),
        parse_tab_count(tab_switch_count)
    )

    cursor.execute(
        """
        UPDATE submissions
        SET
            submitted_at = GETDATE(),
            score = ?,
            tab_switch_count = ?,
            is_auto_submitted = ?
        WHERE id = ?
          AND submitted_at IS NULL
        """,
        (
            score,
            tab_switch_count,
            1 if is_auto else 0,
            submission_id
        )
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


@app.route("/")
@role_required("student", "teacher", "admin")
def home():
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT
                id AS exam_id,
                title,
                duration_minutes,
                total_questions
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
    exam_id = request.form.get("exam_id", "").strip()

    if not student_id:
        flash("Vui lòng đăng nhập lại.")
        return redirect(url_for("auth.login"))

    if not exam_id.isdigit():
        flash("Vui lòng chọn đề thi.")
        return redirect(url_for("home"))

    exam_id = int(exam_id)

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        exam = get_exam(cursor, exam_id)

        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        questions = get_exam_questions(cursor, exam_id)

        if not questions:
            flash("Đề thi chưa có câu hỏi.")
            return redirect(url_for("home"))

        if already_submitted(cursor, exam_id, student_id):
            flash("Bạn đã nộp đề thi này rồi.")
            return redirect(url_for("home"))

        submission = get_submission(cursor, exam_id, student_id)

        if not submission:
            cursor.execute(
                """
                INSERT INTO submissions
                    (
                        exam_id,
                        student_id,
                        started_at,
                        score,
                        tab_switch_count,
                        is_auto_submitted
                    )
                VALUES (?, ?, GETDATE(), 0, 0, 0)
                """,
                (exam_id, student_id)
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

        if already_submitted(cursor, exam_id, student_id):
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
                tab_switch_count=submission.get("tab_switch_count", 0)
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
            tab_switch_count=submission.get("tab_switch_count", 0)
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

    if not str(question_id).isdigit():
        return jsonify({"success": False, "message": "Câu hỏi không hợp lệ."}), 400

    question_id = int(question_id)

    if selected not in ("A", "B", "C", "D", ""):
        return jsonify({"success": False, "message": "Đáp án không hợp lệ."}), 400

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        submission = get_submission(cursor, exam_id, student_id)

        if not submission:
            return jsonify({"success": False, "message": "Không tìm thấy lượt thi."}), 403

        if submission["remaining_seconds"] <= 0:
            return jsonify({"success": False, "message": "Đã hết thời gian làm bài."}), 403

        cursor.execute(
            """
            SELECT q.correct_option
            FROM exam_questions eq
            JOIN questions q ON q.id = eq.question_id
            WHERE eq.exam_id = ?
              AND q.id = ?
            """,
            (exam_id, question_id)
        )

        question = fetch_one(cursor)

        if not question:
            return jsonify({"success": False, "message": "Câu hỏi không thuộc đề thi."}), 400

        correct_option = (question["correct_option"] or "").strip().upper()
        is_correct = 1 if selected and selected == correct_option else 0
        selected_value = selected if selected else None

        save_answer(
            cursor,
            submission["id"],
            question_id,
            selected_value,
            is_correct
        )

        cursor.execute(
            """
            UPDATE submissions
            SET tab_switch_count =
                CASE
                    WHEN tab_switch_count < ? THEN ?
                    ELSE tab_switch_count
                END
            WHERE id = ?
              AND submitted_at IS NULL
            """,
            (tab_count, tab_count, submission["id"])
        )

        conn.commit()

        return jsonify({"success": True, "message": "Đã lưu đáp án."})

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


@app.route("/save-tab-switch/<int:exam_id>", methods=["POST"])
@role_required("student")
def save_tab_switch(exam_id):
    student_id = session.get("user_id")
    data = request.get_json(silent=True) or {}

    tab_count = parse_tab_count(data.get("tab_switch_count", 0))

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        submission = get_submission(cursor, exam_id, student_id)

        if not submission:
            return jsonify({
                "success": False,
                "message": "Không tìm thấy lượt thi."
            }), 403

        if submission["remaining_seconds"] <= 0:
            return jsonify({
                "success": False,
                "message": "Đã hết thời gian làm bài."
            }), 403

        cursor.execute(
            """
            UPDATE submissions
            SET tab_switch_count =
                CASE
                    WHEN tab_switch_count < ? THEN ?
                    ELSE tab_switch_count
                END
            WHERE id = ?
              AND submitted_at IS NULL
            """,
            (tab_count, tab_count, submission["id"])
        )

        conn.commit()

        return jsonify({
            "success": True,
            "tab_switch_count": tab_count
        })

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

        if already_submitted(cursor, exam_id, student_id):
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

        tab_switches = parse_tab_count(
            request.form.get("tab_switch_count", 0)
        )

        expired = submission["remaining_seconds"] <= 0
        auto_flag = request.form.get("is_auto_submitted") == "1"

        result = finalize_submission(
            cursor,
            submission,
            questions,
            form_data=request.form,
            is_auto=(auto_flag or expired),
            tab_switch_count=tab_switches
        )

        conn.commit()

        return render_template("result.html", **result)

    except RuntimeError:
        conn.rollback()
        flash("Bài thi đã được nộp trước đó.")
        return redirect(url_for("home"))

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    app.run(debug=True, port=5001)
