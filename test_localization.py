import sys
sys.path.insert(0, r"e:\Program\Website\shop-pilot")
from app.services.persian_localization import to_jalali, to_persian_digits, format_persian_number, to_english_digits

# Test Jalali date conversion
test_date = __import__("datetime").date(2026, 12, 3)
result = to_jalali(test_date, "%Y/%m/%d")
print(f"Test 1 - Gregorian to Jalali: {test_date} -> {result}")
# Expected: approximately 1405/09/12

# Test Persian digits conversion
result2 = to_persian_digits(12345)
print(f"Test 2 - Persian digits: 12345 -> {result2}")
# Expected: ۱۲۳۴۵

# Test Persian number formatting
result3 = format_persian_number(125000)
print(f"Test 3 - Persian number: 125000 -> {result3}")
# Expected: ۱۲۵,۰۰۰

# Test English digits conversion
result4 = to_english_digits('۱۲۳۴۵')
print(f"Test 4 - English digits: ۱۲۳۴۵ -> {result4}")
# Expected: 12345

# Test None handling
result5 = to_jalali(None)
print(f"Test 5 - None handling: None -> '{result5}'")
# Expected: ''

result6 = to_persian_digits(None)
print(f"Test 6 - None handling: None -> '{result6}'")
# Expected: ''

result7 = format_persian_number(None)
print(f"Test 7 - None handling: None -> '{result7}'")
# Expected: ''

# Test float conversion
result8 = to_persian_digits(12.345)
print(f"Test 8 - Float digits: 12.345 -> {result8}")
# Expected: ۱۲.۳۴۵

# Test negative numbers
result9 = to_persian_digits(-12345)
print(f"Test 9 - Negative: -12345 -> {result9}")
# Expected: -۱۲۳۴۵

# Test decimal
result10 = format_persian_number(125000.50)
print(f"Test 10 - Decimal: 125000.50 -> {result10}")
# Expected: ۱۲۵,۰۰۰.۵۰

print("\nAll basic tests completed!")