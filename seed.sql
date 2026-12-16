-- Dữ liệu mẫu. Chạy sau schema.sql, chỉ chạy một lần.
USE edutest;
GO

-- id 1-4 phải khớp với tài khoản trong routes/auth.py
SET IDENTITY_INSERT users ON;
INSERT INTO users (id, username, password_hash, full_name, email, role, status) VALUES
(1, 'admin', 'xem routes/auth.py', N'Quản trị viên Hệ thống', 'admin@edutest.local', 'admin', 'active'),
(2, 'giaovien', 'xem routes/auth.py', N'Nguyễn Văn Giáo Viên', 'giaovien@edutest.local', 'teacher', 'active'),
(3, 'hocsinh', 'xem routes/auth.py', N'Đỗ Thị Ngọc Hoa', 'hocsinh@edutest.local', 'student', 'active'),
(4, 'locked_user', 'xem routes/auth.py', N'Tài khoản Bị Khóa', 'locked_user@edutest.local', 'student', 'locked');
SET IDENTITY_INSERT users OFF;

INSERT INTO questions (topic, difficulty, content, option_a, option_b, option_c, option_d, correct_option, created_by) VALUES
(N'Phần cứng', 'easy', N'Thiết bị nào là thiết bị nhập dữ liệu?', N'Màn hình', N'Bàn phím', N'Máy in', N'Loa', 'B', 2),
(N'Phần cứng', 'easy', N'Đơn vị nhỏ nhất để đo thông tin là gì?', N'Byte', N'Bit', N'Kilobyte', N'Megabyte', 'B', 2),
(N'Phần cứng', 'easy', N'1 Byte bằng bao nhiêu bit?', N'4', N'8', N'16', N'32', 'B', 2),
(N'Phần cứng', 'medium', N'Bộ nhớ nào mất dữ liệu khi tắt máy?', N'ROM', N'RAM', N'Ổ cứng SSD', N'USB', 'B', 2),
(N'Phần cứng', 'easy', N'CPU là viết tắt của cụm từ nào?', N'Central Processing Unit', N'Computer Personal Unit', N'Central Program Utility', N'Control Power Unit', 'A', 2),
(N'Phần mềm', 'easy', N'Phần mềm nào là hệ điều hành?', N'Microsoft Word', N'Google Chrome', N'Windows', N'Photoshop', 'C', 2),
(N'Mạng', 'easy', N'Giao thức nào dùng để truy cập web có mã hoá?', N'FTP', N'HTTPS', N'SMTP', N'POP3', 'B', 2),
(N'Mạng', 'medium', N'Địa chỉ IPv4 dài bao nhiêu bit?', N'16', N'32', N'64', N'128', 'B', 2),
(N'Mạng', 'medium', N'DNS dùng để làm gì?', N'Đổi tên miền thành địa chỉ IP', N'Mã hoá tệp', N'Gửi thư điện tử', N'Diệt virus', 'A', 2),
(N'Lập trình', 'easy', N'Flask là framework web của ngôn ngữ nào?', N'PHP', N'Java', N'Python', N'C#', 'C', 2),
(N'Lập trình', 'medium', N'Số nhị phân 1010 bằng số thập phân nào?', N'8', N'10', N'12', N'14', 'B', 2),
(N'Lập trình', 'medium', N'Cấu trúc nào hoạt động theo nguyên tắc vào trước ra trước?', N'Ngăn xếp', N'Hàng đợi', N'Cây', N'Đồ thị', 'B', 2),
(N'Cơ sở dữ liệu', 'easy', N'Câu lệnh SQL nào dùng để lấy dữ liệu?', N'INSERT', N'UPDATE', N'SELECT', N'DELETE', 'C', 2),
(N'Cơ sở dữ liệu', 'medium', N'Khoá chính dùng để làm gì?', N'Định danh duy nhất mỗi bản ghi', N'Sắp xếp cột', N'Nén dữ liệu', N'Sao lưu bảng', 'A', 2),
(N'An toàn thông tin', 'easy', N'Mật khẩu nào an toàn nhất?', N'123456', N'password', N'Ngày sinh', N'Chuỗi dài gồm chữ, số và ký hiệu', 'D', 2);
GO
