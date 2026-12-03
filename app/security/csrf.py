""" ShopPilot CSRF Protection """

def generate_csrf_token():
    """Generate a CSRF token for forms."""
    from flask_wtf.csrf import generate_csrf
    return generate_csrf()


def validate_csrf_token(token):
    """Validate a CSRF token."""
    from flask_wtf.csrf import validate_csrf
    try:
        validate_csrf(token)
        return True, None
    except Exception as e:
        return False, str(e)
