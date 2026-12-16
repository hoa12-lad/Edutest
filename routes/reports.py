"""Blueprint báo cáo thống kê cho giảng viên (ED-13).

- GET /reports/                      : trang báo cáo có biểu đồ Chart.js (teacher / admin)
- GET /reports/api/exam/<exam_id>    : dữ liệu JSON cho biểu đồ (teacher / admin)

Dữ liệu lấy từ các truy vấn ED-11 trong routes/reports_queries.py.
"""
from datetime import date, datetime
from decimal import Decimal

from flask import Blueprint, jsonify, render_template, request, session

from db import fetch_all, get_db_connection
from routes.auth import role_required
from routes.reports_queries import (
    get_exam_summary,
    get_question_accuracy,
    get_score_distribution,
)

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")

REPORT_ROLES = ("teacher", "admin")


def _plain(value):
    """Đổi Decimal / datetime của MySQL sang kiểu JSON serialize được."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


@reports_bp.route("/")
@role_required(*REPORT_ROLES)
def report_page():
    selected_exam_id = request.args.get("exam_id", type=int)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT e.id AS exam_id, e.title AS exam_title,
                   COUNT(s.id) AS total_submissions
            FROM exams e
            LEFT JOIN submissions s ON s.exam_id = e.id
            GROUP BY e.id, e.title
            ORDER BY e.id DESC
            """
        )
        exams = fetch_all(cursor)
    finally:
        cursor.close()
        conn.close()

    return render_template(
        "reports.html",
        exams=exams,
        selected_exam_id=selected_exam_id,
    )


@reports_bp.route("/api/exam/<int:exam_id>")
def exam_stats(exam_id):
    # API trả JSON nên tự kiểm tra quyền (không redirect như role_required)
    if "user_id" not in session:
        return jsonify({"error": "Chưa đăng nhập."}), 401
    if session.get("role") not in REPORT_ROLES:
        return jsonify({"error": "Bạn không có quyền xem báo cáo."}), 403

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        summary = get_exam_summary(cursor, exam_id)
        if not summary:
            return jsonify({"error": "Không tìm thấy kỳ thi."}), 404
        distribution = get_score_distribution(cursor, exam_id)
        accuracy = get_question_accuracy(cursor, exam_id)
    finally:
        cursor.close()
        conn.close()

    return jsonify(
        {
            "summary": _plain(summary),
            "distribution": _plain(distribution),
            "accuracy": _plain(accuracy),
        }
    )
