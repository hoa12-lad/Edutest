import pyodbc
from flask import Blueprint, render_template, request, redirect, url_for, flash

questions_bp = Blueprint("questions", __name__, url_prefix="/questions")


def get_sql_connection():
    conn_str = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=localhost;"
        "DATABASE=edutest;"
        "Trusted_Connection=yes;"
    )
    return pyodbc.connect(conn_str)


@questions_bp.route("/")
def question_list():
    topic = request.args.get("topic", "").strip()
    difficulty = request.args.get("difficulty", "").strip().lower()
    keyword = request.args.get("q", "").strip()

    sql = """
        SELECT question_id, topic, difficulty, content,
               option_a, option_b, option_c, option_d,
               correct_answer, created_at
        FROM questions
        WHERE 1=1
    """
    params = []

    if topic:
        sql += " AND topic LIKE ?"
        params.append(f"%{topic}%")

    if difficulty in ("easy", "medium", "hard"):
        sql += " AND difficulty = ?"
        params.append(difficulty)

    if keyword:
        sql += " AND content LIKE ?"
        params.append(f"%{keyword}%")

    sql += " ORDER BY question_id DESC"

    conn = get_sql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(sql, params)
        columns = [col[0] for col in cursor.description]
        questions = [dict(zip(columns, row)) for row in cursor.fetchall()]
        return render_template(
            "questions.html",
            questions=questions,
            selected_topic=topic,
            selected_difficulty=difficulty,
            keyword=keyword,
        )
    finally:
        cursor.close()
        conn.close()


@questions_bp.route("/add", methods=["POST"])
def add_question():
    topic = request.form.get("topic", "Tin học").strip() or "Tin học"
    difficulty = request.form.get("difficulty", "medium").strip().lower()
    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"

    content = request.form.get("content", "").strip()
    option_a = request.form.get("option_a", "").strip()
    option_b = request.form.get("option_b", "").strip()
    option_c = request.form.get("option_c", "").strip()
    option_d = request.form.get("option_d", "").strip()
    correct_answer = request.form.get("correct_answer", "").strip().upper()

    if not all([content, option_a, option_b, option_c, option_d]) or correct_answer not in ("A", "B", "C", "D"):
        flash("Vui lòng nhập đầy đủ nội dung câu hỏi, 4 đáp án và chọn đáp án đúng (A, B, C hoặc D).")
        return redirect(url_for("questions.question_list"))

    conn = get_sql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO questions
            (topic, difficulty, content, option_a, option_b, option_c, option_d, correct_answer)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (topic, difficulty, content, option_a, option_b, option_c, option_d, correct_answer),
        )
        conn.commit()
        flash("Đã thêm câu hỏi mới vào ngân hàng câu hỏi.")
    except Exception as exc:
        conn.rollback()
        flash(f"Lỗi khi thêm câu hỏi: {exc}")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("questions.question_list"))


@questions_bp.route("/edit/<int:question_id>", methods=["POST"])
def edit_question(question_id):
    topic = request.form.get("topic", "Tin học").strip() or "Tin học"
    difficulty = request.form.get("difficulty", "medium").strip().lower()
    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"

    content = request.form.get("content", "").strip()
    option_a = request.form.get("option_a", "").strip()
    option_b = request.form.get("option_b", "").strip()
    option_c = request.form.get("option_c", "").strip()
    option_d = request.form.get("option_d", "").strip()
    correct_answer = request.form.get("correct_answer", "").strip().upper()

    if not all([content, option_a, option_b, option_c, option_d]) or correct_answer not in ("A", "B", "C", "D"):
        flash("Thông tin chỉnh sửa chưa hợp lệ.")
        return redirect(url_for("questions.question_list"))

    conn = get_sql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            UPDATE questions
            SET topic = ?,
                difficulty = ?,
                content = ?,
                option_a = ?,
                option_b = ?,
                option_c = ?,
                option_d = ?,
                correct_answer = ?
            WHERE question_id = ?
            """,
            (topic, difficulty, content, option_a, option_b, option_c, option_d, correct_answer, question_id),
        )
        conn.commit()
        flash("Đã cập nhật câu hỏi.")
    except Exception as exc:
        conn.rollback()
        flash(f"Lỗi khi cập nhật câu hỏi: {exc}")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("questions.question_list"))


@questions_bp.route("/delete/<int:question_id>", methods=["POST"])
def delete_question(question_id):
    conn = get_sql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM questions WHERE question_id = ?", (question_id,))
        conn.commit()
        flash("Đã xóa câu hỏi khỏi ngân hàng.")
    except Exception as exc:
        conn.rollback()
        flash(f"Lỗi khi xóa câu hỏi: {exc}")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("questions.question_list"))
