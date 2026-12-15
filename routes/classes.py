import random
import string
from flask import Blueprint, request, jsonify, session

classes_bp = Blueprint("classes", __name__, url_prefix="/api/classes")


def _get_current_user():
    """
    Lấy user hiện tại từ session (ưu tiên), có fallback qua header khi test API nhanh.
    """
    user_id = session.get("user_id")
    role = session.get("role")

    if user_id is None:
        header_uid = request.headers.get("X-User-Id")
        header_role = request.headers.get("X-User-Role")
        if header_uid and header_uid.isdigit():
            user_id = int(header_uid)
            role = header_role or "student"

    if user_id is None:
        return None
    return {"id": int(user_id), "role": role}


def _get_conn():
    """
    Tự động dùng kết nối DB của app.py nếu có, tránh phụ thuộc cứng vào 1 driver.
    """
    from app import get_db_connection
    return get_db_connection()


def _is_mysql(conn):
    return "mysql" in type(conn).__module__.lower()


def _sql(conn, query):
    return query if _is_mysql(conn) else query.replace("%s", "?")


def _rows_to_dicts(cursor, rows):
    if not rows:
        return []
    if isinstance(rows[0], dict):
        return rows
    cols = [col[0] for col in cursor.description]
    return [dict(zip(cols, r)) for r in rows]


def _row_to_dict(cursor, row):
    if row is None:
        return None
    if isinstance(row, dict):
        return row
    cols = [col[0] for col in cursor.description]
    return dict(zip(cols, row))


def _generate_unique_code(cursor, conn, length=6):
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(random.choices(alphabet, k=length))
        cursor.execute(_sql(conn, "SELECT id FROM classes WHERE class_code = %s"), (code,))
        if not cursor.fetchone():
            return code


# 1. TẠO LỚP HỌC & SINH MÃ MỜI (teacher / admin)
@classes_bp.route("", methods=["POST"])
def create_class():
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["role"] not in ("teacher", "admin"):
        return jsonify({"error": "Chỉ giáo viên hoặc quản trị viên mới được tạo lớp"}), 403

    data = request.get_json(silent=True) or request.form or {}
    class_name = (data.get("class_name") or data.get("name") or "").strip()
    if not class_name:
        return jsonify({"error": "Tên lớp học (class_name) không được để trống"}), 400

    conn = _get_conn()
    cursor = conn.cursor()
    try:
        class_code = _generate_unique_code(cursor, conn)

        if _is_mysql(conn):
            cursor.execute(
                """
                INSERT INTO classes (class_code, class_name, teacher_id)
                VALUES (%s, %s, %s)
                """,
                (class_code, class_name, user["id"])
            )
            class_id = cursor.lastrowid
        else:
            cursor.execute(
                """
                INSERT INTO classes (class_code, class_name, teacher_id)
                OUTPUT INSERTED.id
                VALUES (?, ?, ?)
                """,
                (class_code, class_name, user["id"])
            )
            class_id = cursor.fetchone()[0]

        conn.commit()
        return jsonify({
            "message": "Tạo lớp học thành công",
            "data": {
                "id": class_id,
                "class_code": class_code,
                "class_name": class_name,
                "teacher_id": user["id"]
            }
        }), 201
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Lỗi khi tạo lớp: {exc}"}), 500
    finally:
        cursor.close()
        conn.close()


# 2. SINH / CẬP NHẬT MÃ MỜI MỚI CHO LỚP (chủ lớp / admin)
@classes_bp.route("/<int:class_id>/invite-code", methods=["POST"])
def regenerate_invite_code(class_id):
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["role"] not in ("teacher", "admin"):
        return jsonify({"error": "Không có quyền sinh mã mời"}), 403

    conn = _get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(_sql(conn, "SELECT * FROM classes WHERE id = %s"), (class_id,))
        cls = _row_to_dict(cursor, cursor.fetchone())
        if not cls:
            return jsonify({"error": "Không tìm thấy lớp học"}), 404
        if user["role"] != "admin" and cls["teacher_id"] != user["id"]:
            return jsonify({"error": "Bạn không phải giáo viên phụ trách lớp này"}), 403

        new_code = _generate_unique_code(cursor, conn)
        cursor.execute(
            _sql(conn, "UPDATE classes SET class_code = %s WHERE id = %s"),
            (new_code, class_id)
        )
        conn.commit()

        return jsonify({
            "message": "Sinh mã mời mới thành công",
            "data": {
                "id": class_id,
                "class_name": cls["class_name"],
                "class_code": new_code
            }
        }), 200
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Lỗi khi sinh mã mời: {exc}"}), 500
    finally:
        cursor.close()
        conn.close()


# 3. HỌC SINH GỬI YÊU CẦU THAM GIA LỚP BẰNG MÃ MỜI
@classes_bp.route("/join", methods=["POST"])
def request_join_class():
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["role"] not in ("student", "teacher", "admin"):
        return jsonify({"error": "Vai trò không hợp lệ"}), 403

    data = request.get_json(silent=True) or request.form or {}
    class_code = (data.get("class_code") or "").strip().upper()
    if not class_code:
        return jsonify({"error": "Vui lòng nhập mã mời (class_code)"}), 400

    conn = _get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(
            _sql(conn, "SELECT id, class_name, teacher_id FROM classes WHERE class_code = %s"),
            (class_code,)
        )
        cls = _row_to_dict(cursor, cursor.fetchone())
        if not cls:
            return jsonify({"error": "Mã mời lớp không tồn tại"}), 404

        cursor.execute(
            _sql(conn, "SELECT id, status FROM class_members WHERE class_id = %s AND student_id = %s"),
            (cls["id"], user["id"])
        )
        existing = _row_to_dict(cursor, cursor.fetchone())

        if existing:
            if existing["status"] == "approved":
                return jsonify({"message": "Bạn đã là thành viên của lớp này", "status": "approved"}), 200
            if existing["status"] == "pending":
                return jsonify({"message": "Yêu cầu tham gia lớp đang chờ giáo viên duyệt", "status": "pending"}), 200

            # Nếu từng bị rejected thì cho gửi lại trạng thái pending
            cursor.execute(
                _sql(conn, "UPDATE class_members SET status = 'pending' WHERE id = %s"),
                (existing["id"],)
            )
            conn.commit()
            return jsonify({
                "message": "Đã gửi lại yêu cầu tham gia lớp",
                "data": {"class_id": cls["id"], "class_name": cls["class_name"], "status": "pending"}
            }), 200

        if _is_mysql(conn):
            cursor.execute(
                """
                INSERT INTO class_members (class_id, student_id, status)
                VALUES (%s, %s, 'pending')
                """,
                (cls["id"], user["id"])
            )
            member_id = cursor.lastrowid
        else:
            cursor.execute(
                """
                INSERT INTO class_members (class_id, student_id, status)
                OUTPUT INSERTED.id
                VALUES (?, ?, 'pending')
                """,
                (cls["id"], user["id"])
            )
            member_id = cursor.fetchone()[0]

        conn.commit()
        return jsonify({
            "message": "Gửi yêu cầu tham gia lớp thành công, chờ giáo viên duyệt",
            "data": {
                "id": member_id,
                "class_id": cls["id"],
                "class_name": cls["class_name"],
                "status": "pending"
            }
        }), 201
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Lỗi khi gửi yêu cầu vào lớp: {exc}"}), 500
    finally:
        cursor.close()
        conn.close()


# 4. DANH SÁCH HỌC SINH XIN VÀO / THÀNH VIÊN LỚP (giáo viên phụ trách / admin)
@classes_bp.route("/<int:class_id>/members", methods=["GET"])
def list_class_members(class_id):
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["role"] not in ("teacher", "admin"):
        return jsonify({"error": "Chỉ giáo viên hoặc quản trị viên mới được xem danh sách thành viên"}), 403

    status_filter = (request.args.get("status") or "").strip().lower()

    conn = _get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(_sql(conn, "SELECT id, teacher_id, class_name FROM classes WHERE id = %s"), (class_id,))
        cls = _row_to_dict(cursor, cursor.fetchone())
        if not cls:
            return jsonify({"error": "Không tìm thấy lớp học"}), 404
        if user["role"] != "admin" and cls["teacher_id"] != user["id"]:
            return jsonify({"error": "Bạn không phải giáo viên phụ trách lớp này"}), 403

        base_sql = """
            SELECT cm.id, cm.class_id, cm.student_id, cm.status, cm.joined_at,
                   u.username, u.full_name, u.email
            FROM class_members cm
            JOIN users u ON cm.student_id = u.id
            WHERE cm.class_id = %s
        """
        params = [class_id]
        if status_filter in ("pending", "approved", "rejected"):
            base_sql += " AND cm.status = %s"
            params.append(status_filter)
        base_sql += " ORDER BY cm.joined_at DESC"

        cursor.execute(_sql(conn, base_sql), tuple(params))
        members = _rows_to_dicts(cursor, cursor.fetchall())

        return jsonify({
            "class_id": class_id,
            "class_name": cls["class_name"],
            "members": members
        }), 200
    finally:
        cursor.close()
        conn.close()


# 5. DUYỆT HOẶC TỪ CHỐI HỌC SINH THAM GIA LỚP
@classes_bp.route("/<int:class_id>/members/<int:student_id>/review", methods=["PATCH", "POST"])
def review_student_request(class_id, student_id):
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["role"] not in ("teacher", "admin"):
        return jsonify({"error": "Chỉ giáo viên hoặc quản trị viên mới được duyệt học sinh"}), 403

    data = request.get_json(silent=True) or request.form or {}
    decision = (data.get("status") or data.get("action") or "").strip().lower()
    if decision == "approve":
        decision = "approved"
    elif decision == "reject":
        decision = "rejected"

    if decision not in ("approved", "rejected"):
        return jsonify({"error": "Trạng thái duyệt phải là 'approved' hoặc 'rejected'"}), 400

    conn = _get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(_sql(conn, "SELECT id, teacher_id FROM classes WHERE id = %s"), (class_id,))
        cls = _row_to_dict(cursor, cursor.fetchone())
        if not cls:
            return jsonify({"error": "Không tìm thấy lớp học"}), 404
        if user["role"] != "admin" and cls["teacher_id"] != user["id"]:
            return jsonify({"error": "Bạn không phải giáo viên phụ trách lớp này"}), 403

        cursor.execute(
            _sql(conn, "SELECT id, status FROM class_members WHERE class_id = %s AND student_id = %s"),
            (class_id, student_id)
        )
        member = _row_to_dict(cursor, cursor.fetchone())
        if not member:
            return jsonify({"error": "Không tìm thấy yêu cầu tham gia lớp của học sinh này"}), 404

        cursor.execute(
            _sql(conn, "UPDATE class_members SET status = %s WHERE class_id = %s AND student_id = %s"),
            (decision, class_id, student_id)
        )
        conn.commit()

        return jsonify({
            "message": "Đã duyệt học sinh vào lớp" if decision == "approved" else "Đã từ chối yêu cầu vào lớp",
            "data": {
                "class_id": class_id,
                "student_id": student_id,
                "status": decision
            }
        }), 200
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Lỗi khi cập nhật trạng thái học sinh: {exc}"}), 500
    finally:
        cursor.close()
        conn.close()
