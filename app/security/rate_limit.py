""" ShopPilot Rate Limiting """

class RateLimiter:
    """Rate limiter configuration and checks."""

    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        """Initialize rate limiter with Flask app."""
        from flask_limiter import Limiter
        from flask_limiter.util import get_remote_address

        self.limiter = Limiter(
            app=app,
            key_func=get_remote_address,
            default_limits=["200 per day", "50 per hour"],
            headers_enabled=True,
        )

    def check_rate_limit(self, identifier, limit, period):
        """Check if an identifier has exceeded the rate limit.

        Returns (allowed, remaining, reset) tuple.
        """
        from flask_limiter.util import get_remote_address

        # Use the limiter to check
        if hasattr(self, 'limiter') and self.limiter:
            return self.limiter.limit(limit, period=period)(lambda: (True, 0, 0))
        else:
            # Fallback: always allow if no limiter configured
            return True, 0, 0


def check_rate_limit_simple(limit="200 per day", period="hour"):
    """Simple rate limit check function.

    Returns True if within limit, False if exceeded.
    """
    from flask import request, g, session

    # Initialize rate limit tracking in session if not present
    if 'rate_limit' not in session:
        session['rate_limit'] = {}

    identifier = request.remote_addr
    now = __import__('time').time()

    # Clean old entries
    session['rate_limit'] = {
        k: v for k, v in session['rate_limit'].items()
        if now - v[0] < 60  # Keep only last minute
    }

    if identifier in session['rate_limit']:
        count = session['rate_limit'][identifier][1] + 1
        session['rate_limit'][identifier] = [now, count]

        # Get limit and count
        limit_count = int(limit.split()[0])
        if count >= limit_count:
            return False, count, limit_count
    else:
        session['rate_limit'][identifier] = [now, 1]
        limit_count = int(limit.split()[0])
        return True, 1, limit_count

    return True, session['rate_limit'][identifier][1], limit_count
