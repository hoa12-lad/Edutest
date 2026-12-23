SET NOCOUNT ON;
SET XACT_ABORT ON;

IF NOT EXISTS (SELECT 1 FROM exams)
BEGIN
    BEGIN TRAN;
    DECLARE @creator INT = (SELECT TOP 1 id FROM users ORDER BY id);

    INSERT INTO exams (title, duration_minutes, total_questions, created_by, created_at)
    SELECT N'Kiểm tra Tin học lớp 10', 45, COUNT(*), @creator, GETDATE()
    FROM questions WHERE topic = N'Tin học lớp 10';

    DECLARE @exam INT = SCOPE_IDENTITY();

    INSERT INTO exam_questions (exam_id, question_id, question_order)
    SELECT @exam, id, ROW_NUMBER() OVER (ORDER BY id)
    FROM questions WHERE topic = N'Tin học lớp 10';
    COMMIT;
END

SELECT e.id, e.total_questions, COUNT(eq.id) AS linked
FROM exams e LEFT JOIN exam_questions eq ON eq.exam_id = e.id
GROUP BY e.id, e.total_questions;