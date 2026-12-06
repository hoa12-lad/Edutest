# Quy trình Rà soát Tích hợp & Pull Request (ED-10)

## 1. Quy ước nhánh & Pull Request
- Nhánh tính năng tách từ `develop`: `feat/<ten-chuc-nang>` hoặc `fix/<ten-loi>`.
<<<<<<< HEAD
- Commit gắn mã thẻ Jira: `feat(ED-x): mo ta ngan gon` hoặc `fix(ED-x): mo ta ngan gon`.
- Tạo Pull Request gộp vào `develop` để tích hợp chung; chỉ gộp `develop` -> `main` khi bản tích hợp chạy ổn định và được thống nhất (hạn chế push trực tiếp lên `main`).

## 2. Danh mục kiểm tra trước khi Merge PR
- [x] Không có xung đột (Merge conflicts) trên `app.py`, `requirements.txt`, `schema.sql`.
- [ ] Đúng tên bảng và cột theo chuẩn `schema.sql` (`ED-20`) — kiểm tra `users`, `classes`, `class_members`, `exams` (`duration_minutes`), `questions` (`correct_option`), `exam_sessions`, `submissions`, `submission_answers`.
- [ ] Route chức năng (đăng nhập, quản lý lớp học, ca thi) đã bọc kiểm tra đăng nhập và phân quyền RBAC (`ED-1`).
- [ ] Chạy thử local trên nhánh tích hợp không phát sinh lỗi import, lỗi route hoặc lỗi truy vấn SQL.

## 3. Nhật ký rà soát tích hợp đã thực hiện
- **PR #1 (`feat/hoa-auth` -> `main`):** Tích hợp module đăng nhập và phân quyền (`ED-1`) — Đạt.
- **PR #2 (`develop` -> `main`) & PR #3 (`main` -> `develop`):** Giải quyết xung đột route `/` và `/exam-home` trên `app.py`, đồng bộ module đăng nhập (`ED-1`) với thi trực tuyến (`ED-3`) — Đạt.
- **Rà soát ghép module lớp học & ca thi:** Kiểm tra đối chiếu bảng `classes`, `class_members`, `exam_sessions`, `submissions` và chạy thử luồng thực tế trước khi chốt PR.
=======
- Commit gắn mã thẻ Jira: `feat(ED-x): mo ta ngan gon`.
- Tạo Pull Request gộp vào `develop`, không push trực tiếp lên `main`.

## 2. Danh mục kiểm tra trước khi Merge PR
- [ ] Không có xung đột (Merge conflicts) trên `app.py`, `requirements.txt`, `schema.sql`.
- [ ] Đúng tên bảng và cột theo chuẩn `schema.sql` (`ED-20`).
- [ ] Route chức năng đã bọc kiểm tra đăng nhập và phân quyền RBAC (`ED-1`).
- [ ] Chạy thử local trên nhánh `develop` không phát sinh lỗi import hoặc lỗi định tuyến.

## 3. Nhật ký rà soát tích hợp đã thực hiện
- **PR #1 (`feat/hoa-auth` -> `main`):** Tích hợp module đăng nhập và phân quyền (`ED-1`) — Đạt.
- **PR #2 (`develop` -> `main`) & PR #3 (`main` -> `develop`):** Giải quyết xung đột route `/` và `/exam-home` trên `app.py`, đồng bộ module đăng nhập (`ED-1`) với thi trực tuyến (`ED-3`) — Đạt.
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
