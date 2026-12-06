import os
from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
from dotenv import load_dotenv
from config import Config
from routes.auth import auth_bp
from routes.classes import classes_bp
from routes.questions import questions_bp

load_dotenv()
app.config.from_object(Config)
app.secret_key = os.getenv("SECRET_KEY", "edutest-secret-key")

app.register_blueprint(auth_bp)
app.register_blueprint(questions_bp)
app.register_blueprint(classes_bp)

# KẾT NỐI MYSQL
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "edutest")
    )


# KIỂM TRA THỜI GIAN CÒN LẠI
def get_exam_time(cursor, exam_id):
    cursor.execute(
        """
        SELECT
            duration,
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


# TRANG CHỦ
@app.route("/")
def home():
    return '<h3>EduTest is running!</h3><a href="/exam-room">Vào phòng thi thử nghiệm (ED-6)</a>'

@app.route('/exam-room')
def exam_room():
    sample_exam = {
        "title": "Kiểm tra 15 phút - Môn Tin học",
        "duration": 1800  # Đổi thành 10 nếu muốn test tự động thu bài sau 10 giây
    }
    sample_questions = [
        {
            "id": 1,
            "content": "Thiết bị nào sau đây là thiết bị nhập dữ liệu của máy tính?",
            "A": "Màn hình",
            "B": "Bàn phím",
            "C": "Máy in",
            "D": "Loa"
        },
        {
            "id": 2,
            "content": "Đơn vị cơ bản nhỏ nhất để đo lường thông tin trong tin học là gì?",
            "A": "Byte",
            "B": "Bit",
            "C": "Kilobyte",
            "D": "Megabyte"
        },
        {
            "id": 3,
            "content": "Kiến trúc hệ thống của dự án EduTest được xây dựng theo mô hình mấy tầng?",
            "A": "1 tầng",
            "B": "2 tầng",
            "C": "3 tầng",
            "D": "4 tầng"
        }
    ]
    return render_template(
        "exam_room.html",
        exam=sample_exam,
        questions=sample_questions,
        student_name="Trần Nhật Khánh Phương"
    )

@app.route('/submit-exam', methods=['POST'])
def submit_exam():
    is_auto = request.form.get("is_auto_submitted", "0")
    trang_thai = "Tự động thu bài (Hết giờ / Vi phạm chuyển tab)" if is_auto == "1" else "Thí sinh chủ động nộp bài"
    return f"<h3>Đã ghi nhận bài làm!</h3><p>Trạng thái nộp: <b>{trang_thai}</b></p><p>Dữ liệu gửi lên: {dict(request.form)}</p>"

if __name__ == '__main__':
    app.run(debug=True)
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
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM questions ORDER BY RAND() LIMIT 10"
        )
        questions = cursor.fetchall()

        if len(questions) < 10:
            flash("Cần ít nhất 10 câu hỏi trong ngân hàng câu hỏi.")
            return redirect(url_for("home"))

        cursor.execute(
            """
            INSERT INTO exams (exam_name, duration)
            VALUES (%s, %s)
            """,
            (exam_name, duration)
        )

        exam_id = cursor.lastrowid

        for index, question in enumerate(questions, start=1):
            cursor.execute(
                """
                INSERT INTO exam_questions
                (exam_id, question_id, question_order)
                VALUES (%s, %s, %s)
                """,
                (exam_id, question["question_id"], index)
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
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM exams WHERE exam_id = %s",
            (exam_id,)
        )
        exam = cursor.fetchone()

        if not exam:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        time_info = get_exam_time(cursor, exam_id)

        if time_info["remaining_seconds"] <= 0:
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
            WHERE eq.exam_id = %s
            ORDER BY eq.question_order
            """,
            (exam_id,)
        )

        questions = cursor.fetchall()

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
    cursor = conn.cursor(dictionary=True)

    try:
        # KIỂM TRA ĐỀ THI VÀ THỜI GIAN
        time_info = get_exam_time(cursor, exam_id)

        if not time_info:
            flash("Không tìm thấy đề thi.")
            return redirect(url_for("home"))

        if time_info["remaining_seconds"] <= 0:
            flash("Đã hết thời gian. Hệ thống không nhận bài nộp muộn.")
            return redirect(url_for("home"))

        # LẤY ĐÁP ÁN ĐÚNG
        cursor.execute(
            """
            SELECT q.question_id, q.correct_answer
            FROM exam_questions eq
            JOIN questions q
                ON eq.question_id = q.question_id
            WHERE eq.exam_id = %s
            """,
            (exam_id,)
        )

        questions = cursor.fetchall()

        if not questions:
            flash("Đề thi không có câu hỏi.")
            return redirect(url_for("home"))

        # CHẤM ĐIỂM
        correct_count = 0

        for question in questions:
            selected = request.form.get(
                f"question_{question['question_id']}", ""
            ).upper()

            if selected == question["correct_answer"].upper():
                correct_count += 1

        total_questions = len(questions)

        score = round(
            correct_count * 10 / total_questions, 2
        )

        # LƯU KẾT QUẢ
        cursor.execute(
            """
            INSERT INTO submissions
            (exam_id, student_id, score)
            VALUES (%s, %s, %s)
            """,
            (exam_id, int(student_id), score)
        )

        submission_id = cursor.lastrowid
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
    app.run(debug=True)
