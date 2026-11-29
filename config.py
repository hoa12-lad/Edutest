import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'edutest-secret-key-2026'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///edutest.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_LOGIN_ATTEMPTS = 5
