import csv
import io
import unicodedata
from flask import Blueprint, Response, render_template, request, redirect, url_for, flash, session

from db import fetch_all, get_db_connection
from routes.auth import role_required

questions_bp = Blueprint("questions", __name__, url_prefix="/questions")

VALID_DIFFICULTIES = {"easy", "medium", "hard"}
VALID_ANSWERS = {"A", "B", "C", "D"}
PAGE_SIZE = 20
REQUIRED_IMPORT_COLUMNS = [
    "content",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "correct_answer",
]


def _question_key(content, *options):
    """Hai câu là trùng khi nội dung và 4 đáp án giống nhau (bỏ qua khoảng trắng thừa)."""
    return tuple(
        " ".join(unicodedata.normalize("NFC", text or "").split())
        for text in (content, *options)
    )


def _existing_keys(cursor):
    cursor.execute("SELECT content, option_a, option_b, option_c, option_d FROM questions")
    return {_question_key(*row) for row in cursor.fetchall()}


@questions_bp.route("/")
@role_required("teacher", "admin")
def question_list():
    topic = request.args.get("topic", "").strip()
    difficulty = request.args.get("difficulty", "").strip().lower()
    keyword = request.args.get("q", "").strip()

    page = max(request.args.get("page", 1, type=int), 1)

    sql = """
        SELECT id AS question_id, topic, difficulty, content,
               option_a, option_b, option_c, option_d,
               correct_option AS correct_answer, created_at
        FROM questions
    """
    where = " WHERE 1=1"
    params = []

    if topic:
        where += " AND topic LIKE ?"
        params.append(f"%{topic}%")

    if difficulty in VALID_DIFFICULTIES:
        where += " AND difficulty = ?"
        params.append(difficulty)

    if keyword:
        where += " AND content LIKE ?"
        params.append(f"%{keyword}%")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM questions" + where, params)
        total = cursor.fetchone()[0]
        total_pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
        page = min(page, total_pages)

        cursor.execute(
            sql + where + " ORDER BY id DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
            params + [(page - 1) * PAGE_SIZE, PAGE_SIZE],
        )
        questions = fetch_all(cursor)
        return render_template(
            "questions.html",
            questions=questions,
            selected_topic=topic,
            selected_difficulty=difficulty,
            keyword=keyword,
            page=page,
            total=total,
            total_pages=total_pages,
        )
    finally:
        cursor.close()
        conn.close()


@questions_bp.route("/add", methods=["POST"])
@role_required("teacher", "admin")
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

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if _question_key(content, option_a, option_b, option_c, option_d) in _existing_keys(cursor):
            flash("Câu hỏi này đã có trong ngân hàng, không thêm lại.")
            return redirect(url_for("questions.question_list"))

        cursor.execute(
            """
            INSERT INTO questions
            (topic, difficulty, content, option_a, option_b, option_c, option_d, correct_option, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (topic, difficulty, content, option_a, option_b, option_c, option_d, correct_answer, session["user_id"]),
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
@role_required("teacher", "admin")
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

    conn = get_db_connection()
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
                correct_option = ?
            WHERE id = ?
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
@role_required("teacher", "admin")
def delete_question(question_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM questions WHERE id = ?", (question_id,))
        conn.commit()
        flash("Đã xóa câu hỏi khỏi ngân hàng.")
    except Exception as exc:
        conn.rollback()
        flash("Không xóa được: câu hỏi này đã được dùng trong đề thi.")
        print(f"Lỗi xóa câu hỏi {question_id}: {exc}")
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
@role_required("teacher", "admin")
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

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        seen = _existing_keys(cursor)
        new_items = []
        for item in valid_items:
            key = _question_key(*item[2:7])
            if key not in seen:
                seen.add(key)
                new_items.append(item)

        if new_items:
            cursor.executemany(
                """
                INSERT INTO questions
                (topic, difficulty, content, option_a, option_b, option_c, option_d, correct_option, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [item + (session["user_id"],) for item in new_items],
            )
            conn.commit()

        flash(f"Đã nhập {len(new_items)} câu hỏi mới, bỏ qua {len(valid_items) - len(new_items)} câu trùng.")
        for err in errors[:10]:
            flash(err)
    except Exception as exc:
        conn.rollback()
        flash(f"Lỗi khi nhập câu hỏi vào CSDL: {exc}")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("questions.question_list"))

@questions_bp.route("/template")
@role_required("teacher", "admin")
def download_template():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["topic", "difficulty", *REQUIRED_IMPORT_COLUMNS])
    writer.writerow(["Tin học lớp 10", "easy", "1 byte bằng bao nhiêu bit?", "4", "8", "16", "32", "B"])
    return Response(
        output.getvalue().encode("utf-8-sig"),  # BOM để Excel hiện đúng tiếng Việt
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=mau_cau_hoi.csv"},
    )