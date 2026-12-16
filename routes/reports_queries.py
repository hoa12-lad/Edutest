from typing import Any, Dict, List, Optional

from db import fetch_all, fetch_one


def get_exam_summary(
    cursor: Any,
    exam_id: int,
    class_id: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """
    Tổng hợp kết quả thi theo kỳ thi.
    """
    _ = class_id
    sql = """
        SELECT
            e.id AS exam_id,
            e.title AS exam_title,
            COUNT(s.id) AS total_submissions,
            ROUND(COALESCE(AVG(s.score), 0), 2) AS avg_score,
            ROUND(COALESCE(MAX(s.score), 0), 2) AS max_score,
            ROUND(COALESCE(MIN(s.score), 0), 2) AS min_score
        FROM exams e
        LEFT JOIN submissions s
            ON s.exam_id = e.id
            AND s.score IS NOT NULL
        WHERE e.id = ?
        GROUP BY e.id, e.title
    """
    cursor.execute(sql, (exam_id,))
    return fetch_one(cursor)


def get_score_distribution(
    cursor: Any,
    exam_id: int,
    class_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Thống kê phổ điểm theo từng khoảng điểm (thang 10) và tỷ lệ %.
    """
    _ = class_id
    sql = """
        WITH score_buckets AS (
            SELECT 1 AS bucket_order, N'Dưới 5.0' AS score_range, 0.0 AS min_score, 4.999 AS max_score
            UNION ALL
            SELECT 2, '5.0 - 6.4', 5.0, 6.499
            UNION ALL
            SELECT 3, '6.5 - 7.9', 6.5, 7.999
            UNION ALL
            SELECT 4, '8.0 - 8.9', 8.0, 8.999
            UNION ALL
            SELECT 5, '9.0 - 10.0', 9.0, 10.0
        ),
        valid_submissions AS (
            SELECT s.score
            FROM submissions s
            JOIN exams e ON s.exam_id = e.id
            WHERE e.id = ?
              AND s.score IS NOT NULL
        ),
        bucket_counts AS (
            SELECT
                b.bucket_order,
                b.score_range,
                COUNT(vs.score) AS student_count
            FROM score_buckets b
            LEFT JOIN valid_submissions vs
                ON vs.score BETWEEN b.min_score AND b.max_score
            GROUP BY b.bucket_order, b.score_range
        ),
        total_stat AS (
            SELECT COALESCE(SUM(student_count), 0) AS total_students
            FROM bucket_counts
        )
        SELECT
            bc.score_range,
            bc.student_count,
            CASE
                WHEN ts.total_students = 0 THEN 0.00
                ELSE ROUND(bc.student_count * 100.0 / ts.total_students, 2)
            END AS percentage
        FROM bucket_counts bc
        CROSS JOIN total_stat ts
        ORDER BY bc.bucket_order ASC
    """
    cursor.execute(sql, (exam_id,))
    return fetch_all(cursor)


def get_question_accuracy(
    cursor: Any,
    exam_id: int,
    class_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Tính số lượt làm, số lần đúng/sai và tỷ lệ đúng/sai (%) của từng câu hỏi.
    """
    _ = class_id
    sql = """
        SELECT
            q.id AS question_id,
            q.content AS question_content,
            COUNT(sa.id) AS total_attempts,
            COALESCE(SUM(CASE WHEN sa.is_correct = 1 THEN 1 ELSE 0 END), 0) AS correct_count,
            COALESCE(SUM(CASE WHEN sa.is_correct = 0 THEN 1 ELSE 0 END), 0) AS wrong_count,
            CASE
                WHEN COUNT(sa.id) = 0 THEN 0.00
                ELSE ROUND(
                    SUM(CASE WHEN sa.is_correct = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(sa.id),
                    2
                )
            END AS correct_rate,
            CASE
                WHEN COUNT(sa.id) = 0 THEN 0.00
                ELSE ROUND(
                    SUM(CASE WHEN sa.is_correct = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(sa.id),
                    2
                )
            END AS wrong_rate
        FROM questions q
        JOIN submission_answers sa
            ON sa.question_id = q.id
        JOIN submissions s
            ON sa.submission_id = s.id
        JOIN exams e
            ON s.exam_id = e.id
        WHERE e.id = ?
        GROUP BY q.id, q.content
        ORDER BY correct_rate ASC, q.id ASC
    """
    cursor.execute(sql, (exam_id,))
    return fetch_all(cursor)