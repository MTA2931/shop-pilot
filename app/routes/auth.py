"""Authentication routes: login, logout, change password."""

from urllib.parse import urljoin, urlparse

from flask import Blueprint, flash, redirect, render_template, request
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import limiter
from app.services.auth_service import authenticate_admin, change_password as change_admin_password, validate_password, PasswordValidationError

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def is_safe_redirect_url(target: str) -> bool:
    """Check whether a redirect URL points to the current application."""
    if not target:
        return False

    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))

    return (
        test_url.scheme in ("http", "https")
        and ref_url.scheme == test_url.scheme
        and ref_url.netloc == test_url.netloc
    )


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    """Handle administrator login with rate limiting."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin, error = authenticate_admin(
            username,
            password,
            request.remote_addr,
            request.headers.get("User-Agent"),
        )

        if error or admin is None:
            flash(error or "نام کاربری یا رمز عبور اشتباه است.", "danger")
            return render_template("auth/login.html")

        login_user(admin, remember=True)

        if admin.must_change_password:
            flash("لطفا رمز عبور خود را تغییر دهید.", "warning")
            return redirect(url_for("auth.change_password"))

        next_page = request.args.get("next")
        if next_page and is_safe_redirect_url(next_page):
            return redirect(next_page)

        return redirect(url_for("dashboard.index"))

    # GET requests must return the login page instead of falling through.
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Logout the current administrator."""
    from app.services.logging_service import log_activity

    log_activity(
        administrator_id=current_user.id,
        action="logout",
        category="authentication",
        description=f"Administrator logged out: {current_user.username}",
    )
    logout_user()
    flash("با موفقیت خارج شدید.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    """Mandatory or voluntary password change."""
    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if new_password != confirm_password:
            flash("رمز عبور جدید و تایید آن مطابقت ندارند.", "danger")
            return render_template("auth/change_password.html")

        try:
            validate_password(
                new_password,
                current_password=current_password,
                reject_default=True,
            )
        except PasswordValidationError as e:
            flash(str(e), "danger")
            return render_template("auth/change_password.html")

        success, error = change_admin_password(current_user, current_password, new_password)
        if success:
            from flask import session

            session.clear()
            flash("رمز عبور با موفقیت تغییر کرد.", "success")
            if current_user.must_change_password:
                return redirect(url_for("auth.change_password"))
            return redirect(url_for("settings.profile"))

        flash(error, "danger")
        return render_template("auth/change_password.html")

    return render_template("auth/change_password.html")
