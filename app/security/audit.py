""" ShopPilot Security Audit """

from flask import current_app
from flask_login import current_user
from app.extensions import db
from app.models.activity_log import ActivityLog


class SecurityEventType:
    """Enumeration of security event types for consistent logging."""

    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILED = "login_failed"
    LOGIN_LOCKED = "login_locked"
    LOGIN_RATE_LIMIT = "login_rate_limit"
    LOGOUT = "logout"
    PASSWORD_CHANGED = "password_changed"
    PASSWORD_RESET = "password_reset"
    CSRF_FAILED = "csrf_failed"
    CSRF_VALIDATED = "csrf_validated"
    AUTHORIZATION_FAILED = "authorization_failed"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    FILE_UPLOAD = "file_upload"
    FILE_DELETE = "file_delete"
    PERMISSION_DENIED = "permission_denied"
    SESSION_REGENERATED = "session_regenerated"
    SESSION_EXPIRED = "session_expired"