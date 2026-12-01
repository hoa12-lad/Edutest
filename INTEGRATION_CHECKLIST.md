# Quy trình Rà soát Tích hợp & Pull Request (ED-10)

## 1. Quy ước nhánh & Pull Request
- Nhánh tính năng tách từ `develop`: `feat/<ten-chuc-nang>` hoặc `fix/<ten-loi>`.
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