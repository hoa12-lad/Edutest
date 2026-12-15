import csv
import io
from flask import Blueprint, render_template, request, redirect, url_for, flash

questions_bp = Blueprint("questions", __name__, url_prefix="/questions")

VALID_DIFFICULTIES = {"easy", "medium", "hard"}
VALID_ANSWERS = {"A", "B", "C", "D"}
REQUIRED_IMPORT_COLUMNS = [
    "content",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "correct_answer",
]


def get_sql_connection():
    # Nạp pyodbc khi cần để app vẫn khởi động được trên máy chặn/không có thư viện này
    import pyodbc

    conn_str = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=localhost;"
        "DATABASE=edutest;"
        "Trusted_Connection=yes;"
    )
    return pyodbc.connect(conn_str, timeout=5)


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

    if difficulty in VALID_DIFFICULTIES:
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
    if difficulty not in VALID_DIFFICULTIES:
        difficulty = "medium"

    content = request.form.get("content", "").strip()
    option_a = request.form.get("option_a", "").strip()
    option_b = request.form.get("option_b", "").strip()
    option_c = request.form.get("option_c", "").strip()
    option_d = request.form.get("option_d", "").strip()
    correct_answer = request.form.get("correct_answer", "").strip().upper()

    if not all([content, option_a, option_b, option_c, option_d]) or correct_answer not in VALID_ANSWERS:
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
    if difficulty not in VALID_DIFFICULTIES:
        difficulty = "medium"

    content = request.form.get("content", "").strip()
    option_a = request.form.get("option_a", "").strip()
    option_b = request.form.get("option_b", "").strip()
    option_c = request.form.get("option_c", "").strip()
    option_d = request.form.get("option_d", "").strip()
    correct_answer = request.form.get("correct_answer", "").strip().upper()

    if not all([content, option_a, option_b, option_c, option_d]) or correct_answer not in VALID_ANSWERS:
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


def _extract_question_rows(file_storage):
    filename = (file_storage.filename or "").lower()
    raw_rows = []

    if filename.endswith(".xlsx"):
        import openpyxl  # chỉ cần khi nhập file Excel

        wb = openpyxl.load_workbook(file_storage, data_only=True)
        ws = wb.active

        headers = [
            str(cell.value).strip().lower() if cell.value is not None else ""
            for cell in next(ws.iter_rows(min_row=1, max_row=1))
        ]
        for row in ws.iter_rows(min_row=2, values_only=True):
            if all(v is None or str(v).strip() == "" for v in row):
                continue
            item = {
                headers[i]: (str(row[i]).strip() if row[i] is not None else "")
                for i in range(len(headers))
                if headers[i]
            }
            raw_rows.append(item)

    elif filename.endswith(".csv"):
        text = file_storage.stream.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        for r in reader:
            item = {
                (k or "").strip().lower(): (v or "").strip() for k, v in r.items()
            }
            if all(v == "" for v in item.values()):
                continue
            raw_rows.append(item)

    else:
        raise ValueError("Chỉ hỗ trợ file .xlsx hoặc .csv")

    valid_items = []
    errors = []

    for line_num, row in enumerate(raw_rows, start=2):
        missing = [col for col in REQUIRED_IMPORT_COLUMNS if not row.get(col)]
        if missing:
            errors.append(f"Dòng {line_num}: thiếu {', '.join(missing)}")
            continue

        correct_answer = row["correct_answer"].upper()
        if correct_answer not in VALID_ANSWERS:
            errors.append(
                f"Dòng {line_num}: đáp án '{correct_answer}' không hợp lệ (chỉ dùng A, B, C, D)"
            )
            continue

        difficulty = (row.get("difficulty") or "medium").lower()
        if difficulty not in VALID_DIFFICULTIES:
            difficulty = "medium"

        topic = row.get("topic") or "Tin học"

        valid_items.append((
            topic,
            difficulty,
            row["content"],
            row["option_a"],
            row["option_b"],
            row["option_c"],
            row["option_d"],
            correct_answer,
        ))

    return valid_items, errors


@questions_bp.route("/import", methods=["POST"])
def import_questions():
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Vui lòng chọn file Excel (.xlsx) hoặc CSV (.csv).")
        return redirect(url_for("questions.question_list"))

    try:
        valid_items, errors = _extract_question_rows(file)
    except Exception as exc:
        flash(f"Không đọc được file: {exc}")
        return redirect(url_for("questions.question_list"))

    if not valid_items:
        flash("Không có câu hỏi hợp lệ nào để nhập.")
        for err in errors[:10]:
            flash(err)
        return redirect(url_for("questions.question_list"))

    conn = get_sql_connection()
    cursor = conn.cursor()
    try:
        cursor.executemany(
            """
            INSERT INTO questions
            (topic, difficulty, content, option_a, option_b, option_c, option_d, correct_answer)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            valid_items,
        )
        conn.commit()
        flash(f"Đã nhập thành công {len(valid_items)} câu hỏi vào ngân hàng.")
        for err in errors[:10]:
            flash(err)
    except Exception as exc:
        conn.rollback()
        flash(f"Lỗi khi nhập câu hỏi vào CSDL: {exc}")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("questions.question_list"))