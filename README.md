# EduTest – Hệ thống Tạo đề và Quản lý Kiểm tra Trực tuyến môn Tin học

## Giới thiệu

- Nhóm: 1
- Đề tài: EduTest – Hệ thống Tạo đề và Quản lý Kiểm tra Trực tuyến môn Tin học
- Mô tả: EduTest là ứng dụng web hỗ trợ kiểm tra trắc nghiệm trực tuyến môn Tin học, dành cho giáo viên và học sinh. Giáo viên quản lý ngân hàng câu hỏi (thêm, sửa, xóa, lọc, nhập từ file Excel/CSV) và xem thống kê điểm. Học sinh làm bài có đếm giờ, tự động lưu đáp án, cảnh báo khi chuyển tab và tự động nộp bài. Hệ thống chấm điểm tự động trên máy chủ.
- Công nghệ: Python 3, Flask (Blueprints), HTML5, CSS3, Bootstrap 5, JavaScript, Chart.js, Microsoft SQL Server (pyodbc, python-dotenv). Quản lý bằng Git, GitHub, Jira Scrum (mã dự án `ED`).
- Link Jira: https://nguyenthuhaqntk.atlassian.net/jira/software/projects/ED/boards/6/backlog

## Cài đặt và chạy

1. Yêu cầu: Python 3, Microsoft SQL Server, SQL Server Management Studio (SSMS), ODBC Driver 17 for SQL Server.
2. Tải mã nguồn và cài thư viện:

   ```bash
   git clone https://github.com/hoa12-lad/Edutest.git
   cd Edutest
   pip install -r requirements.txt
   ```

3. Tạo cơ sở dữ liệu: trong SSMS, mở và Execute (F5) lần lượt theo đúng thứ tự, khi đang chọn database `edutest` cho hai file cuối:
   1. `schema.sql`
   2. `seed.sql`
   3. `sql/seed_tin10_exam1002.sql`
   4. `sql/create_exam_tin10.sql`

   Mặc định ứng dụng kết nối tới `localhost` bằng Windows Authentication. Nếu máy khác cấu hình này, tạo file `.env` ở thư mục gốc:

   ```
   DB_SERVER=localhost\SQLEXPRESS
   DB_NAME=edutest
   DB_DRIVER=ODBC Driver 17 for SQL Server
   # Chỉ cần khi dùng SQL Server Authentication
   DB_USER=
   DB_PASSWORD=
   ```

4. Chạy chương trình: `python app.py`, rồi mở http://127.0.0.1:5001
5. Tài khoản dùng thử:

   | Vai trò | Tên đăng nhập | Mật khẩu |
   |---|---|---|
   | Quản trị viên | `admin` | `Admin@123` |
   | Giáo viên | `giaovien` | `Gv@123` |
   | Học sinh | `hocsinh` | `Hs@123` |

## Thành viên

| Mã SV | Họ và tên | GitHub | Email commit | Vai trò |
|---|---|---|---|---|
| 25S1020038 | Đỗ Thị Ngọc Hoa | hoa12-lad | dothingochoa12042007@gmail.com | Nhóm trưởng |
| 25S1020027 | Nguyễn Thu Hà | Nguyen-Thu-Ha | nguyenthuhaqntk@gmail.com | Thành viên |
| 25S1020015 | Trần Thị Huyền Chân | tranthihuyenchan099-byte | tranthihuyenchan099@gmail.com | Thành viên |
| 25S1020082 | Trần Nhật Khánh Phương | trannhatkhanhphuong2804-crypto | trannhatkhanhphuong2804@gmail.com | Thành viên |
| 25S1020010 | Hoàng Thị Ngọc Ánh | nanh25032007-ops | nanh25032007@gmail.com | Thành viên |

## Phân công và đóng góp

| Mã SV | Họ và tên | Nhiệm vụ chính | PR tiêu biểu | Đóng góp (%) |
|---|---|---|---|---|
| 25S1020038 | Đỗ Thị Ngọc Hoa | Tích hợp, review và merge PR; đăng nhập, phân quyền; chuyển sang SQL Server; báo cáo thống kê; giao diện | #1, #11, #12, #17 | 100 |
| 25S1020027 | Nguyễn Thu Hà | Ngân hàng câu hỏi (CRUD, lọc, nhập file, phân trang); nối luồng thi với SQL Server; dữ liệu đề Tin học 10 | #10, #15, #18 | 90 |
| 25S1020015 | Trần Thị Huyền Chân | Luồng làm bài thi và chấm điểm | #2 | 90 |
| 25S1020082 | Trần Nhật Khánh Phương | Giao diện phòng thi; kịch bản kiểm thử; ERD và tài liệu kỹ thuật | #6, #9, #13 | 90 |
| 25S1020010 | Hoàng Thị Ngọc Ánh | Bảng lớp học, ca thi và API lớp học; kiểm thử, slide và demo | #7, #8 | 90 |

Ghi chú: Không có.

## Thiết kế Cơ sở dữ liệu (SQL Server)

Cơ sở dữ liệu `edutest` gồm **9 bảng quan hệ** được định nghĩa chi tiết trong file `schema.sql`:

### Sơ đồ thực thể liên kết (ERD)
![Sơ đồ ERD EduTest](docs/erd_edutest.png)

### Mô tả chi tiết các bảng dữ liệu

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

## API lớp học và ca thi

Các API yêu cầu đăng nhập. Giáo viên quản lý lớp của mình, quản trị viên quản lý mọi lớp. Học sinh gửi yêu cầu bằng mã mời và chỉ xem lịch lớp đã được duyệt.

| Phương thức | Đường dẫn | Chức năng |
|---|---|---|
| GET, POST | `/api/classes` | Liệt kê lớp được phép xem, tạo lớp |
| POST | `/api/classes/join` | Học sinh gửi `class_code` |
| POST | `/api/classes/<class_id>/invite-code` | Đổi mã mời |
| GET | `/api/classes/<class_id>/members` | Xem thành viên |
| POST, PATCH | `/api/classes/<class_id>/members/<student_id>/review` | Duyệt hoặc từ chối bằng `status` |
| GET | `/api/classes/available-exams` | Xem đề được phép lên lịch |
| GET, POST | `/api/classes/<class_id>/sessions` | Xem và tạo ca thi |
| POST | `/api/classes/<class_id>/sessions/<session_id>/close` | Đóng ca thi |

Khi tạo ca, gửi JSON gồm `exam_id`, `start_time`, `end_time`. Thời gian dùng ISO 8601 không kèm múi giờ, theo giờ máy chủ. Ca kết thúc phải sau giờ bắt đầu và không trùng lịch ca chưa đóng của cùng lớp. Luồng làm bài hiện chưa kiểm tra lịch ca thi.

Với CSDL đã tạo trước khi cập nhật `schema.sql`, kiểm tra các ca có thời gian không hợp lệ rồi chạy đoạn SQL sau trong SSMS.

```sql
USE edutest;
GO
IF EXISTS (SELECT 1 FROM exam_sessions WHERE end_time <= start_time)
    THROW 50001, 'Can sua thoi gian cac ca thi truoc khi cap nhat.', 1;
GO
IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE name = 'CK_exam_sessions_time'
               AND parent_object_id = OBJECT_ID('dbo.exam_sessions'))
    ALTER TABLE dbo.exam_sessions WITH CHECK
        ADD CONSTRAINT CK_exam_sessions_time CHECK (end_time > start_time);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_exam_sessions_class_time'
               AND object_id = OBJECT_ID('dbo.exam_sessions'))
    CREATE INDEX IX_exam_sessions_class_time ON dbo.exam_sessions (class_id, start_time, end_time);
GO
```
