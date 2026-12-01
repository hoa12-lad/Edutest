# Integration Checklist - EduTest

## 1. Quy ước nhánh & Pull Request
<<<<<<< HEAD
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
=======
- **Tạo nhánh:** Tách nhánh mới trực tiếp từ `main` theo cú pháp `feat/<ten-chuc-nang>` hoặc `fix/<ten-loi>` (ví dụ: `feat/hoa-auth`, `feat/ha-question-bank`).
- **Commit message:** Gắn mã Jira theo định dạng `feat(ED-x): mo ta ngan gon` hoặc `fix(ED-x): mo ta ngan gon`.
- **Merge code:** Không push trực tiếp lên `main`. Tạo Pull Request từ nhánh tính năng vào `main` sau khi đã kiểm tra chạy ổn định.
>>>>>>> 9299c7b (fix(ED-10): xoa dau xung dot va chuan hoa INTEGRATION_CHECKLIST.md)

## 2. Danh mục kiểm tra trước khi Merge PR
- [x] Không còn xung đột (merge conflict) trên `app.py`, `requirements.txt`, `schema.sql`.
- [ ] Tên bảng và cột khớp chuẩn `schema.sql` (`ED-20`): `users`, `classes`, `class_members`, `exams` (`duration_minutes`), `questions` (`correct_option`), `exam_sessions`, `submissions`, `submission_answers`.
- [ ] Các route chức năng (đăng nhập, quản lý lớp học, ca thi, ngân hàng câu hỏi) đã bọc kiểm tra đăng nhập và phân quyền RBAC (`ED-1`).
- [ ] Chạy thử nghiệm cục bộ không phát sinh lỗi import, lỗi định tuyến (route) hoặc lỗi truy vấn SQL.

## 3. Lịch sử tích hợp đã hoàn thành
- **PR #1 (`feat/hoa-auth` -> `main`):** Tích hợp module đăng nhập và phân quyền (`ED-1`) — Đạt.
<<<<<<< HEAD
- **PR #2 (`develop` -> `main`) & PR #3 (`main` -> `develop`):** Giải quyết xung đột route `/` và `/exam-home` trên `app.py`, đồng bộ module đăng nhập (`ED-1`) với thi trực tuyến (`ED-3`) — Đạt.
>>>>>>> e1bffce04ef92a3027074f57e95ec1509d5ee4ba
=======
- **PR #2 & PR #3:** Giải quyết xung đột route `/` và `/exam-home` trên `app.py`, đồng bộ luồng đăng nhập (`ED-1`) với thi trực tuyến (`ED-3`) — Đạt.
- **Rà soát module lớp học & ca thi (`ED-10`):** Đối chiếu schema bảng `classes`, `class_members`, `exam_sessions`, `submissions` và kiểm thử luồng hoạt động thực tế.
>>>>>>> 9299c7b (fix(ED-10): xoa dau xung dot va chuan hoa INTEGRATION_CHECKLIST.md)
