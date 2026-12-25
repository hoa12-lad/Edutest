SET NOCOUNT ON;

DECLARE @creator_id INT = (SELECT TOP 1 id FROM users ORDER BY id ASC);
DECLARE @start_id INT = ISNULL((SELECT MAX(id) FROM questions), 0);

INSERT INTO questions (
    topic,
    difficulty,
    content,
    option_a,
    option_b,
    option_c,
    option_d,
    correct_option,
    created_by
)
VALUES
    (N'Tin học lớp 10', 'easy', N'Thành phần nào sau đây KHÔNG thuộc kiến trúc máy tính cổ điển Von Neumann?', N'Bộ điều khiển (CU)', N'Bộ số học và logic (ALU)', N'Bộ nhớ trong', N'Màn hình cảm ứng đa điểm', 'D', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Trong hệ nhị phân, số 1011₂ có giá trị thập phân bằng bao nhiêu?', N'9', N'10', N'11', N'13', 'C', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Đơn vị đo lượng thông tin nào lớn nhất trong các đơn vị sau?', N'Kilobyte (KB)', N'Megabyte (MB)', N'Gigabyte (GB)', N'Terabyte (TB)', 'D', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Bit là gì?', N'Đơn vị đo tốc độ truyền mạng', N'Đơn vị nhỏ nhất biểu diễn thông tin dưới dạng 0 hoặc 1', N'Một loại cổng kết nối ngoại vi', N'Một phần mềm hệ thống', 'B', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Thiết bị nào sau đây chủ yếu là thiết bị xuất (output)?', N'Bàn phím', N'Chuột máy tính', N'Máy in', N'Máy quét (Scanner)', 'C', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Hệ điều hành đóng vai trò gì trên máy tính?', N'Trung gian kết nối phần cứng và phần mềm ứng dụng', N'Chỉ dùng để soạn thảo văn bản', N'Thay thế hoàn toàn bộ nhớ RAM', N'Chỉ dùng để duyệt web', 'A', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Phần mềm nào sau đây là phần mềm ứng dụng?', N'Windows 11', N'Linux', N'Microsoft Word', N'BIOS', 'C', @creator_id),
    (N'Tin học lớp 10', 'medium', N'Bảng mã nào sau đây hỗ trợ đầy đủ ký tự tiếng Việt và nhiều ngôn ngữ trên thế giới?', N'ASCII chuẩn 7-bit', N'Unicode (UTF-8)', N'EBCDIC', N'Baudot', 'B', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Thuật toán là gì?', N'Một dãy các bước hữu hạn, rõ ràng để giải quyết một bài toán', N'Một chiếc máy tính chuyên dụng', N'Một ngôn ngữ lập trình bậc cao', N'Một thiết bị lưu trữ dữ liệu', 'A', @creator_id),
    (N'Tin học lớp 10', 'medium', N'Tính chất nào sau đây KHÔNG phải là tính chất của thuật toán?', N'Tính xác định', N'Tính dừng', N'Tính đúng đắn', N'Tính ngẫu nhiên vô hạn', 'D', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Trong biểu diễn thuật toán, hình thoi thường dùng để chỉ điều gì trong lưu đồ?', N'Điểm bắt đầu hoặc kết thúc', N'Bước xử lý hoặc tính toán', N'Rẽ nhánh / kiểm tra điều kiện', N'Nhập hoặc xuất dữ liệu', 'C', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Mạng LAN là viết tắt của cụm từ nào?', N'Local Area Network', N'Large Access Node', N'Link Address Number', N'Logical Application Network', 'A', @creator_id),
    (N'Tin học lớp 10', 'medium', N'Giao thức nào là giao thức nền tảng của Internet dùng để định tuyến và truyền dữ liệu?', N'HTTP / HTTPS', N'TCP/IP', N'FTP', N'SMTP', 'B', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Mạng xã hội mang lại lợi ích nào sau đây trong học tập?', N'Kết nối, trao đổi tài liệu và học nhóm nhanh chóng', N'Tự động làm bài tập thay người dùng', N'Xóa bỏ hoàn toàn nhu cầu đọc sách', N'Làm máy tính chạy nhanh hơn', 'A', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Hành vi nào sau đây thể hiện ứng xử văn minh, an toàn trên môi trường số?', N'Chia sẻ mật khẩu tài khoản cá nhân cho người lạ', N'Kiểm chứng thông tin trước khi chia sẻ', N'Đăng tải thông tin sai lệch gây hoang mang', N'Tải phần mềm bẻ khóa từ nguồn không rõ ràng', 'B', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Mật khẩu nào sau đây có độ mạnh tốt nhất?', N'123456', N'abcdefgh', N'TinHoc10@2026!', N'password123', 'C', @creator_id),
    (N'Tin học lớp 10', 'easy', N'Mã độc (malware) là gì?', N'Phần mềm được thiết kế nhằm gây hại, đánh cắp dữ liệu hoặc chiếm quyền điều khiển', N'Một loại cáp mạng tốc độ cao', N'Một chuẩn định dạng ảnh', N'Một hệ quản trị cơ sở dữ liệu', 'A', @creator_id);

DECLARE @inserted_questions TABLE (
    question_id INT NOT NULL,
    rn INT NOT NULL
);

INSERT INTO @inserted_questions (question_id, rn)
SELECT
    id,
    ROW_NUMBER() OVER (ORDER BY id ASC)
FROM questions
WHERE id > @start_id;