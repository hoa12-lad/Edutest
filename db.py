"""Kết nối SQL Server dùng chung cho toàn bộ ứng dụng."""
import os
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    import pypyodbc as pyodbc

    parts = [
        f"DRIVER={{{os.getenv('DB_DRIVER', 'ODBC Driver 17 for SQL Server')}}}",
        f"SERVER={os.getenv('DB_SERVER', 'localhost')}",
        f"DATABASE={os.getenv('DB_NAME', 'edutest')}",
    ]
    user = os.getenv("DB_USER")
    if user:
        parts += [f"UID={user}", f"PWD={os.getenv('DB_PASSWORD', '')}"]
    else:
        parts.append("Trusted_Connection=yes")
    parts.append("TrustServerCertificate=yes")
    return pyodbc.connect(";".join(parts) + ";", timeout=5)


def fetch_all(cursor):
    cols = [c[0] for c in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def fetch_one(cursor):
    row = cursor.fetchone()
    if row is None:
        return None
    return dict(zip([c[0] for c in cursor.description], row))