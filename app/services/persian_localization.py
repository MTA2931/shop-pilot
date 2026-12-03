"""Centralized Persian Localization Service for ShopPilot.

Provides Jalali date conversion, Persian/English digit conversion,
and combined formatting functions for consistent Persian localization
across the entire application.
"""
from datetime import datetime, date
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
            jd = jdatetime.datetime.from_gregorian(datetime=value)
            return jd.strftime(format_str)
        elif isinstance(value, date):
            jd = jdatetime.date.from_gregorian(date=value)
            return jd.strftime(format_str)
        return str(value)
    except (ValueError, OverflowError) as e:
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
        jd = jdatetime.datetime.from_gregorian(datetime=value)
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