import os


class Config:
    TESTING = False
    SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(32)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
