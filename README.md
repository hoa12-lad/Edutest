# EduTest – Hệ thống Tạo đề và Quản lý Kiểm tra Trực tuyến môn Tin học

**EduTest** là ứng dụng web hỗ trợ giảng viên quản lý ngân hàng câu hỏi trắc nghiệm, tạo đề thi tự động, tổ chức phòng thi trực tuyến có giám sát chống gian lận (đếm ngược thời gian, cảnh báo chuyển tab và tự động nộp bài), chấm điểm tự động và thống kê phổ điểm theo lớp học.

---

## 1. Thành viên nhóm thực hiện

| Họ và tên | Vai trò | Nhiệm vụ chính |
| :--- | :--- | :--- |
| **Đỗ Thị Ngọc Hoa** | Trưởng nhóm / Tích hợp | Quản lý Jira Scrum, review PR, merge code, xác thực & phân quyền (RBAC), kiểm tra bản build demo. |
| **Nguyễn Thu Hà** | Ngân hàng câu hỏi | Hoàn thiện CRUD câu hỏi, lọc/tìm kiếm/phân loại câu hỏi, nhập câu hỏi hàng loạt từ file và đồng bộ luồng đề thi. |
| **Trần Thị Huyền Chân** | Luồng làm bài & Chấm điểm | Sinh đề tự động, giao diện phòng thi trực tuyến, đếm giờ, cảnh báo rời tab, tự động nộp bài và chấm điểm. |
| **Trần Nhật Khánh Phương** | Database & Tài liệu kỹ thuật | Rà soát schema SQL Server, kiểm thử script khởi tạo/dữ liệu mẫu, xuất sơ đồ ERD và cập nhật `README.md`. |
| **Hoàng Thị Ngọc Ánh** | Kiểm thử & Slide/Demo | Lập checklist kiểm thử (`docs/TEST_CASES_ED9.md`), ghi nhận bug, chuẩn bị slide và kịch bản demo. |

---

## 2. Công nghệ sử dụng

* **Backend:** Python 3, Flask (Modular Blueprints), Flask Session.
* **Frontend:** HTML5, CSS3, Bootstrap 5, JavaScript (Countdown Timer, Page Visibility API chống chuyển tab, Chart.js).
* **Cơ sở dữ liệu:** Microsoft SQL Server (kết nối qua `pyodbc` / `python-dotenv`).
* **Quản lý dự án & Mã nguồn:** Git, GitHub (`hoa12-lad/Edutest`), Jira Scrum (`ED`).

---

## 3. Thiết kế Cơ sở dữ liệu (SQL Server)

Cơ sở dữ liệu `edutest` gồm **9 bảng quan hệ** được định nghĩa chi tiết trong file `schema.sql`:

### 3.1. Sơ đồ thực thể liên kết (ERD)
![Sơ đồ ERD EduTest](docs/erd_edutest.png)

### 3.2. Mô tả chi tiết các bảng dữ liệu

| Tên bảng | Mô tả chức năng | Các cột chính & Ràng buộc |
| :--- | :--- | :--- |
| **`users`** | Lưu thông tin tài khoản và phân quyền người dùng | `id` (PK), `username` (UNIQUE), `password_hash`, `full_name`, `email` (UNIQUE), `role` (`admin`, `teacher`, `student`), `status` (`active`, `locked`), `created_at` |
| **`classes`** | Quản lý danh sách lớp học phần | `id` (PK), `class_code` (UNIQUE), `class_name`, `teacher_id` (FK -> `users.id`), `created_at` |
| **`class_members`** | Quản lý sinh viên tham gia và duyệt vào lớp | `id` (PK), `class_id` (FK -> `classes.id`), `student_id` (FK -> `users.id`), `status` (`pending`, `approved`, `rejected`), `joined_at`, `UNIQUE(class_id, student_id)` |
| **`questions`** | Ngân hàng câu hỏi trắc nghiệm môn Tin học | `id` (PK), `topic`, `difficulty` (`easy`, `medium`, `hard`), `content`, `option_a`, `option_b`, `option_c`, `option_d`, `correct_option` (`A`–`D`), `created_by` (FK -> `users.id`), `created_at` |
| **`exams`** | Thông tin cấu trúc đề kiểm tra | `id` (PK), `title`, `duration_minutes` (mặc định 45 phút), `total_questions`, `created_by` (FK -> `users.id`), `created_at` |
| **`exam_questions`** | Bảng trung gian gắn danh sách câu hỏi vào đề thi | `id` (PK), `exam_id` (FK -> `exams.id`), `question_id` (FK -> `questions.id`), `question_order` |
| **`exam_sessions`** | Quản lý lịch tổ chức ca thi cho từng lớp | `id` (PK), `exam_id` (FK -> `exams.id`), `class_id` (FK -> `classes.id`), `start_time`, `end_time`, `status` (`scheduled`, `ongoing`, `closed`) |
| **`submissions`** | Lưu thông tin lượt làm bài, điểm số và vi phạm rời tab | `id` (PK), `session_id` (FK -> `exam_sessions.id`), `exam_id` (FK -> `exams.id`), `student_id` (FK -> `users.id`), `started_at`, `submitted_at`, `score` (`DECIMAL(4,2)`), `tab_switch_count`, `is_auto_submitted`, `UNIQUE(exam_id, student_id)` |
| **`submission_answers`** | Lưu chi tiết từng đáp án sinh viên đã chọn | `id` (PK), `submission_id` (FK -> `submissions.id`), `question_id` (FK -> `questions.id`), `selected_option` (`A`–`D`), `is_correct` |

---

## 4. Hướng dẫn cài đặt và chạy trên máy cá nhân (Local)

### Bước 1: Tải mã nguồn
Clone repository về máy hoặc tải file ZIP từ GitHub và giải nén:
```bash
git clone https://github.com/hoa12-lad/Edutest.git
cd Edutest
```

### Bước 2: Cài đặt thư viện Python
Mở terminal tại thư mục dự án và chạy:
```bash
pip install -r requirements.txt
```

### Bước 3: Khởi tạo cơ sở dữ liệu (SQL Server)
1. Mở **SQL Server Management Studio (SSMS)** và kết nối tới SQL Server trên máy.
2. Mở file `schema.sql` và nhấn **Execute (F5)** để tạo database `edutest` cùng các bảng.
3. Mở file `seed.sql` và nhấn **Execute (F5)** để nạp dữ liệu mẫu.
*(Kiểm tra lại thông tin kết nối trong `config.py` / `db.py` cho khớp với tên server của máy nếu cần).*

### Bước 4: Chạy ứng dụng
```bash
python app.py
```
Sau đó mở trình duyệt và truy cập: `http://127.0.0.1:5001`