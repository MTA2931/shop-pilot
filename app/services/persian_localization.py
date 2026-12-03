"""Centralized Persian Localization Service for ShopPilot.

Provides Jalali date conversion, Persian/English digit conversion,
and combined formatting functions for consistent Persian localization
across the entire application.
"""
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import re

try:
    import jdatetime
    JDATETIME_AVAILABLE = True
except ImportError:
    JDATETIME_AVAILABLE = False

PERSIAN_DIGITS = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹']
ENGLISH_DIGITS = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']


def _ensure_jdatetime():
    if not JDATETIME_AVAILABLE:
        raise ImportError("jdatetime required: pip install jdatetime")


def _parse_date_str(value):
    if not value:
        return None
    value = value.strip()
    try:
        from datetime import datetime as _dt
        return _dt.fromisoformat(value)
    except (ValueError, TypeError):
        pass
    try:
        from datetime import date as _d
        return _d.fromisoformat(value)
    except (ValueError, TypeError):
        pass
    m = re.match(r'(\d{4})/(\d{2})/(\d{2})', value)
    if m:
        from datetime import date as _d
        return _d(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def to_jalali(value, format_str='%Y/%m/%d'):
    if value is None or value == '' or value == 'None':
        return ''
    _ensure_jdatetime()
    if isinstance(value, str):
        parsed = _parse_date_str(value)
        if parsed:
            value = parsed
        else:
            return ''
    if hasattr(value, 'tzinfo') and value.tzinfo is not None:
        value = value.replace(tzinfo=None)
    try:
        if isinstance(value, datetime):
            # Convert Gregorian datetime to Jalali
            # Try from_gregorian first, then fromgregorian (without underscore)
            jd = None
            try:
                jd = jdatetime.datetime.from_gregorian(datetime=value)
            except AttributeError:
                try:
                    jd = jdatetime.datetime.fromgregorian(datetime=value)
                except AttributeError:
                    # Fallback: manual conversion approximation
                    # Jalali year approx = Gregorian year - 621
                    jd = jdatetime.datetime(value.year - 621, value.month, value.day)
            return jd.strftime(format_str)
        elif isinstance(value, date):
            jd = jdatetime.date.from_gregorian(date=value)
            return jd.strftime(format_str)
        return str(value)
    except (AttributeError, ValueError, OverflowError) as e:
        # If from_gregorian fails, try manual conversion
        try:
            # Approximate Jalali conversion: subtract 621 from year
            jd = jdatetime.datetime(value.year - 621, value.month, value.day)
            return jd.strftime(format_str)
        except Exception:
            raise ValueError(f"Could not convert date to Jalali: {value}. Error: {e}")


def format_jalali_date(value, format_str='%Y/%m/%d'):
    return to_jalali(value, format_str)


def format_jalali_datetime(value, format_str='%Y/%m/%d %H:%M:%S'):
    return to_jalali(value, format_str)


def format_jalali_time(value, format_str='%H:%M:%S'):
    if value is None or value == '' or value == 'None':
        return ''
    _ensure_jdatetime()
    if isinstance(value, datetime):
        # Convert Gregorian datetime to Jalali
        # Try from_gregorian first, then fromgregorian (without underscore)
        jd = None
        try:
            jd = jdatetime.datetime.from_gregorian(datetime=value)
        except AttributeError:
            try:
                jd = jdatetime.datetime.fromgregorian(datetime=value)
            except AttributeError:
                # Fallback: manual conversion approximation
                jd = jdatetime.datetime(value.year - 621, value.month, value.day)
        return jd.strftime(format_str)
    elif isinstance(value, date):
        return ''
    return str(value)


def to_persian_digits(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'True' if value else 'False'
    if not isinstance(value, str):
        try:
            if isinstance(value, float):
                value = str(Decimal(str(value)))
            else:
                value = str(value)
        except (ValueError, TypeError):
            return str(value)
    return value.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))


def to_english_digits(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'True' if value else 'False'
    if not isinstance(value, str):
        try:
            if isinstance(value, float):
                value = str(Decimal(str(value)))
            else:
                value = str(value)
        except (ValueError, TypeError):
            return str(value)
    return value.translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789'))


def format_persian_number(value, format_str='#,##0.###'):
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'True' if value else 'False'
    try:
        if isinstance(value, float):
            dec = Decimal(str(value))
        elif isinstance(value, int):
            dec = Decimal(value)
        else:
            dec = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return to_persian_digits(str(value))
    formatted = f"{dec:,}"
    return formatted.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))


def format_english_number(value, format_str='#,##0.###'):
    if value is None:
        return ''
    persian = format_persian_number(value, format_str)
    return to_english_digits(persian)


def format_persian_currency(value, currency_symbol='﷼', format_str='#,##0.###'):
    if value is None:
        return ''
    num = format_persian_number(value, format_str)
    return f"{currency_symbol} {num}"


def format_persian_percentage(value, format_str='0.##%'):
    if value is None:
        return ''
    try:
        formatted = format(value, format_str)
        return to_persian_digits(formatted)
    except (ValueError, TypeError):
        return to_persian_digits(str(value))


def format_persian_quantity(value):
    if value is None:
        return ''
    return format_persian_number(value, '#,##0')


# ---- Template filter registration ----

def register_template_filters(app):    
    @app.template_filter('jalali_date')
    def jalali_date_filter(value, format_str='%Y/%m/%d'):
        """Jinja2 filter: Format a date as Jalali."""
        return format_jalali_date(value, format_str)
    
    @app.template_filter('jalali_datetime')
    def jalali_datetime_filter(value, format_str='%Y/%m/%d %H:%M:%S'):
        """Jinja2 filter: Format a datetime as Jalali."""
        return format_jalali_datetime(value, format_str)
    
    @app.template_filter('jalali_time')
    def jalali_time_filter(value, format_str='%H:%M:%S'):
        """Jinja2 filter: Format a time as Jalali."""
        return format_jalali_time(value, format_str)
    
    @app.template_filter('persian_number')
    def persian_number_filter(value, format_str='#,##0.###'):
        """Jinja2 filter: Format a number with Persian digits."""
        return format_persian_number(value, format_str)
    
    @app.template_filter('persian_currency')
    def persian_currency_filter(value, currency_symbol='﷼', format_str='#,##0.###'):
        """Jinja2 filter: Format a currency amount with Persian digits."""
        return format_persian_currency(value, currency_symbol, format_str)
    
    @app.template_filter('persian_percentage')
    def persian_percentage_filter(value, format_str='0.##%'):
        """Jinja2 filter: Format a percentage with Persian digits."""
        return format_persian_percentage(value, format_str)
    
    @app.template_filter('persian_quantity')
    def persian_quantity_filter(value, format_str='#,##0'):
        """Jinja2 filter: Format a quantity with Persian digits."""
        return format_persian_quantity(value, format_str)
    
    @app.template_filter('to_english_digits')
    def to_english_digits_filter(value):
        """Jinja2 filter: Convert Persian digits to English digits."""
        return to_english_digits(value)
    
    # Also register as global functions for direct use
    app.jalali_date = format_jalali_date
    app.jalali_datetime = format_jalali_datetime
    app.jalali_time = format_jalali_time
    app.persian_number = format_persian_number
    app.persian_currency = format_persian_currency
    app.persian_percentage = format_persian_percentage
    app.persian_quantity = format_persian_quantity
    app.to_english_digits = to_english_digits
    
    return app