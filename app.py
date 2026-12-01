from flask import Flask, render_template, request

app = Flask(__name__)

@app.route('/')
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