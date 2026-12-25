from datetime import datetime
import secrets
import string
from flask import Blueprint, current_app, request, jsonify, session

from db import fetch_all, fetch_one, get_db_connection

classes_bp = Blueprint("classes", __name__, url_prefix="/api/classes")


def _get_current_user():
    """Chỉ lấy người dùng từ session đã đăng nhập."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return {"id": int(user_id), "role": session.get("role")}


def _generate_unique_code(cursor, length=6):
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(length))
        cursor.execute("SELECT id FROM classes WHERE class_code = ?", (code,))
        if not cursor.fetchone():
            return code


def _class_access(cursor, class_id, user, manage=False, lock=False):
    """Trả về lớp nếu người dùng có quyền, kèm mã lỗi HTTP khi bị từ chối."""
    hint = " WITH (UPDLOCK, HOLDLOCK)" if lock else ""
    cursor.execute(
        f"SELECT id, class_name, teacher_id, class_code FROM classes{hint} WHERE id = ?",
        (class_id,),
    )
    cls = fetch_one(cursor)
    if not cls:
        return None, 404
    if user["role"] == "admin" or (
        user["role"] == "teacher" and cls["teacher_id"] == user["id"]
    ):
        return cls, None
    if not manage and user["role"] == "student":
        cursor.execute(
            "SELECT id FROM class_members WHERE class_id = ? AND student_id = ? AND status = 'approved'",
            (class_id, user["id"]),
        )
        if cursor.fetchone():
            return cls, None
    return None, 403


def _access_error(status):
    return jsonify({"error": "Không tìm thấy lớp" if status == 404 else "Bạn không có quyền truy cập lớp này"}), status


def _request_text(*keys):
    data = request.get_json(silent=True) if request.is_json else request.form
    if not hasattr(data, "get"):
        return ""
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


@classes_bp.route("", methods=["GET"])
def list_classes():
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if user["role"] == "admin":
            cursor.execute("SELECT id, class_code, class_name, teacher_id FROM classes ORDER BY id DESC")
        elif user["role"] == "teacher":
            cursor.execute(
                "SELECT id, class_code, class_name, teacher_id FROM classes WHERE teacher_id = ? ORDER BY id DESC",
                (user["id"],),
            )
        elif user["role"] == "student":
            cursor.execute(
                """SELECT c.id, c.class_name, c.teacher_id, m.status
                   FROM classes c JOIN class_members m ON m.class_id = c.id
                   WHERE m.student_id = ? ORDER BY c.id DESC""",
                (user["id"],),
            )
        else:
            return jsonify({"error": "Vai trò không hợp lệ"}), 403
        return jsonify({"classes": fetch_all(cursor)})
    finally:
        cursor.close()
        conn.close()


@classes_bp.route("/available-exams", methods=["GET"])
def available_exams():
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["role"] not in ("teacher", "admin"):
        return jsonify({"error": "Không có quyền quản lý ca thi"}), 403
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        sql = "SELECT id, title, duration_minutes FROM exams"
        params = ()
        if user["role"] == "teacher":
            sql += " WHERE created_by = ?"
            params = (user["id"],)
        cursor.execute(sql + " ORDER BY id DESC", params)
        return jsonify({"exams": fetch_all(cursor)})
    finally:
        cursor.close()
        conn.close()


@classes_bp.route("/<int:class_id>/sessions", methods=["GET", "POST"])
def class_sessions(class_id):
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    writing = request.method == "POST"
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cls, error = _class_access(cursor, class_id, user, manage=writing, lock=writing)
        if error:
            return _access_error(error)
        if not writing:
            cursor.execute(
                """SELECT s.id, s.exam_id, e.title, s.start_time, s.end_time, s.status
                   FROM exam_sessions s JOIN exams e ON e.id = s.exam_id
                   WHERE s.class_id = ? ORDER BY s.start_time DESC""",
                (class_id,),
            )
            rows = fetch_all(cursor)
            for row in rows:
                row["start_time"] = row["start_time"].isoformat()
                row["end_time"] = row["end_time"].isoformat()
            return jsonify({"sessions": rows})

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "Cần gửi dữ liệu JSON"}), 400
        try:
            exam_id = int(data["exam_id"])
            start = datetime.fromisoformat(data["start_time"])
            end = datetime.fromisoformat(data["end_time"])
            if exam_id <= 0 or start.tzinfo or end.tzinfo or end <= start:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return jsonify({"error": "Đề thi hoặc thời gian không hợp lệ. Giờ kết thúc phải sau giờ bắt đầu."}), 400
        cursor.execute("SELECT id, created_by FROM exams WHERE id = ?", (exam_id,))
        exam = fetch_one(cursor)
        if not exam:
            return jsonify({"error": "Không tìm thấy đề thi"}), 404
        if user["role"] != "admin" and exam["created_by"] != user["id"]:
            return jsonify({"error": "Bạn không có quyền dùng đề thi này"}), 403
        cursor.execute(
            """SELECT id FROM exam_sessions
               WHERE class_id = ? AND status <> 'closed' AND start_time < ? AND end_time > ?""",
            (class_id, end, start),
        )
        if cursor.fetchone():
            return jsonify({"error": "Lớp đã có ca thi trùng thời gian"}), 409
        cursor.execute(
            """INSERT INTO exam_sessions (exam_id, class_id, start_time, end_time, status)
               OUTPUT INSERTED.id VALUES (?, ?, ?, ?, 'scheduled')""",
            (exam_id, class_id, start, end),
        )
        session_id = cursor.fetchone()[0]
        conn.commit()
        return jsonify({"message": "Đã tạo ca thi", "id": session_id}), 201
    except Exception:
        conn.rollback()
        current_app.logger.exception("Không thể xử lý ca thi của lớp %s", class_id)
        return jsonify({"error": "Không thể xử lý ca thi. Vui lòng thử lại."}), 500
    finally:
        cursor.close()
        conn.close()


@classes_bp.route("/<int:class_id>/sessions/<int:session_id>/close", methods=["POST"])
def close_class_session(class_id, session_id):
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cls, error = _class_access(cursor, class_id, user, manage=True, lock=True)
        if error:
            return _access_error(error)
        cursor.execute(
            "SELECT id FROM exam_sessions WHERE id = ? AND class_id = ?", (session_id, class_id)
        )
        if not cursor.fetchone():
            return jsonify({"error": "Không tìm thấy ca thi"}), 404
        cursor.execute(
            "UPDATE exam_sessions SET status = 'closed' WHERE id = ? AND class_id = ?",
            (session_id, class_id),
        )
        conn.commit()
        return jsonify({"message": "Đã đóng ca thi"})
    except Exception:
        conn.rollback()
        current_app.logger.exception("Không thể đóng ca thi %s", session_id)
        return jsonify({"error": "Không thể đóng ca thi"}), 500
    finally:
        cursor.close()
        conn.close()


# 1. TẠO LỚP HỌC & SINH MÃ MỜI (teacher / admin)
@classes_bp.route("", methods=["POST"])
def create_class():
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["role"] not in ("teacher", "admin"):
        return jsonify({"error": "Chỉ giáo viên hoặc quản trị viên mới được tạo lớp"}), 403

    class_name = _request_text("class_name", "name")
    if not class_name or len(class_name) > 100:
        return jsonify({"error": "Tên lớp học (class_name) không được để trống"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        class_code = _generate_unique_code(cursor)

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
    except Exception:
        conn.rollback()
        current_app.logger.exception("Không thể tạo lớp")
        return jsonify({"error": "Không thể tạo lớp"}), 500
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

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM classes WHERE id = ?", (class_id,))
        cls = fetch_one(cursor)
        if not cls:
            return jsonify({"error": "Không tìm thấy lớp học"}), 404
        if user["role"] != "admin" and cls["teacher_id"] != user["id"]:
            return jsonify({"error": "Bạn không phải giáo viên phụ trách lớp này"}), 403

        new_code = _generate_unique_code(cursor)
        cursor.execute(
            "UPDATE classes SET class_code = ? WHERE id = ?",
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
    except Exception:
        conn.rollback()
        current_app.logger.exception("Không thể đổi mã mời lớp %s", class_id)
        return jsonify({"error": "Không thể đổi mã mời"}), 500
    finally:
        cursor.close()
        conn.close()


# 3. HỌC SINH GỬI YÊU CẦU THAM GIA LỚP BẰNG MÃ MỜI
@classes_bp.route("/join", methods=["POST"])
def request_join_class():
    user = _get_current_user()
    if not user:
        return jsonify({"error": "Vui lòng đăng nhập"}), 401
    if user["role"] != "student":
        return jsonify({"error": "Chỉ học sinh được gửi yêu cầu tham gia lớp"}), 403

    class_code = _request_text("class_code").upper()
    if not class_code:
        return jsonify({"error": "Vui lòng nhập mã mời (class_code)"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, class_name, teacher_id FROM classes WHERE class_code = ?",
            (class_code,)
        )
        cls = fetch_one(cursor)
        if not cls:
            return jsonify({"error": "Mã mời lớp không tồn tại"}), 404

        cursor.execute(
            "SELECT id, status FROM class_members WHERE class_id = ? AND student_id = ?",
            (cls["id"], user["id"])
        )
        existing = fetch_one(cursor)

        if existing:
            if existing["status"] == "approved":
                return jsonify({"message": "Bạn đã là thành viên của lớp này", "status": "approved"}), 200
            if existing["status"] == "pending":
                return jsonify({"message": "Yêu cầu tham gia lớp đang chờ giáo viên duyệt", "status": "pending"}), 200

            # Nếu từng bị rejected thì cho gửi lại trạng thái pending
            cursor.execute(
                "UPDATE class_members SET status = 'pending' WHERE id = ?",
                (existing["id"],)
            )
            conn.commit()
            return jsonify({
                "message": "Đã gửi lại yêu cầu tham gia lớp",
                "data": {"class_id": cls["id"], "class_name": cls["class_name"], "status": "pending"}
            }), 200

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
    except Exception:
        conn.rollback()
        current_app.logger.exception("Không thể gửi yêu cầu vào lớp")
        return jsonify({"error": "Không thể gửi yêu cầu vào lớp"}), 500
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

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, teacher_id, class_name FROM classes WHERE id = ?", (class_id,))
        cls = fetch_one(cursor)
        if not cls:
            return jsonify({"error": "Không tìm thấy lớp học"}), 404
        if user["role"] != "admin" and cls["teacher_id"] != user["id"]:
            return jsonify({"error": "Bạn không phải giáo viên phụ trách lớp này"}), 403

        base_sql = """
            SELECT cm.id, cm.class_id, cm.student_id, cm.status, cm.joined_at,
                   u.username, u.full_name, u.email
            FROM class_members cm
            JOIN users u ON cm.student_id = u.id
            WHERE cm.class_id = ?
        """
        params = [class_id]
        if status_filter in ("pending", "approved", "rejected"):
            base_sql += " AND cm.status = ?"
            params.append(status_filter)
        base_sql += " ORDER BY cm.joined_at DESC"

        cursor.execute(base_sql, tuple(params))
        members = fetch_all(cursor)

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

    decision = _request_text("status", "action").lower()
    if decision == "approve":
        decision = "approved"
    elif decision == "reject":
        decision = "rejected"

    if decision not in ("approved", "rejected"):
        return jsonify({"error": "Trạng thái duyệt phải là 'approved' hoặc 'rejected'"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, teacher_id FROM classes WHERE id = ?", (class_id,))
        cls = fetch_one(cursor)
        if not cls:
            return jsonify({"error": "Không tìm thấy lớp học"}), 404
        if user["role"] != "admin" and cls["teacher_id"] != user["id"]:
            return jsonify({"error": "Bạn không phải giáo viên phụ trách lớp này"}), 403

        cursor.execute(
            "SELECT id, status FROM class_members WHERE class_id = ? AND student_id = ?",
            (class_id, student_id)
        )
        member = fetch_one(cursor)
        if not member:
            return jsonify({"error": "Không tìm thấy yêu cầu tham gia lớp của học sinh này"}), 404

        cursor.execute(
            "UPDATE class_members SET status = ? WHERE class_id = ? AND student_id = ?",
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
    except Exception:
        conn.rollback()
        current_app.logger.exception("Không thể cập nhật thành viên lớp %s", class_id)
        return jsonify({"error": "Không thể cập nhật trạng thái học sinh"}), 500
    finally:
        cursor.close()
        conn.close()
