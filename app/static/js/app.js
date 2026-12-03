// ShopPilot - Main JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Theme toggle
    const root = document.documentElement;
    const themeBtn = document.getElementById('theme');

    try {
        const saved = localStorage.getItem('theme');
        if (saved) root.setAttribute('data-theme', saved);
    } catch (e) {}

    function syncIcon() {
        if (!themeBtn) return;
        themeBtn.innerHTML = root.getAttribute('data-theme') === 'dark'
            ? '<i class="fa-regular fa-sun"></i>'
            : '<i class="fa-regular fa-moon"></i>';
    }
    syncIcon();

    if (themeBtn) {
        themeBtn.addEventListener('click', function() {
            const isDark = root.getAttribute('data-theme') === 'dark';
            root.setAttribute('data-theme', isDark ? 'light' : 'dark');
            try { localStorage.setItem('theme', isDark ? 'light' : 'dark'); } catch (e) {}
            syncIcon();
        });
    }

    // Mobile sidebar toggle
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const sidebar = document.querySelector('.sidebar');
    const mobileOverlay = document.getElementById('mobileOverlay');

    function toggleMobileMenu() {
        if (!sidebar || !mobileOverlay) return;
        const isOpen = sidebar.classList.contains('open');
        if (isOpen) {
            sidebar.classList.remove('open');
            mobileOverlay.style.display = 'none';
        } else {
            sidebar.classList.add('open');
            mobileOverlay.style.display = 'block';
        }
    }

    if (mobileMenuBtn) {
        mobileMenuBtn.addEventListener('click', toggleMobileMenu);
    }
    if (mobileOverlay) {
        mobileOverlay.addEventListener('click', function() {
            if (sidebar) sidebar.classList.remove('open');
            mobileOverlay.style.display = 'none';
        });
    }

    // Auto-dismiss alerts after 8 seconds
    setTimeout(function() {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            alert.style.transition = 'opacity 0.5s ease';
            alert.style.opacity = '0';
            setTimeout(function() { if (alert.parentElement) alert.remove(); }, 500);
        });
    }, 8000);

    // Confirm destructive actions
    const deleteForms = document.querySelectorAll('form[data-confirm]');
    deleteForms.forEach(function(form) {
        form.addEventListener('submit', function(e) {
            const msg = form.getAttribute('data-confirm') || 'آیا از انجام این عملیات اطمینان دارید؟';
            if (!confirm(msg)) {
                e.preventDefault();
                return false;
            }
        });
    });

    // Order status change via select
    const statusSelects = document.querySelectorAll('.order-status-select');
    statusSelects.forEach(function(select) {
        select.addEventListener('change', function() {
            const orderId = select.getAttribute('data-order-id');
            const newStatus = select.value;
            const form = document.getElementById('statusForm_' + orderId);
            if (form) {
                const input = form.querySelector('input[name="status"]');
                if (input) input.value = newStatus;
                form.submit();
            }
        });
    });

    // Print-friendly: hide sidebar on print
    window.addEventListener('beforeprint', function() {
        const sb = document.querySelector('.sidebar');
        if (sb) sb.style.display = 'none';
    });
    window.addEventListener('afterprint', function() {
        const sb = document.querySelector('.sidebar');
        if (sb) sb.style.display = '';
    });
});

// Helper: format number with Persian/Arabic digits
function toPersianDigits(num) {
    const persianDigits = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
    return num.toString().replace(/\d/g, d => persianDigits[parseInt(d)]);
}

// Helper: format currency with comma separators
function formatCurrency(amount) {
    return amount.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}
// --- Persian Digit Conversion ---

const PERSIAN_DIGITS = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
const ENGLISH_DIGITS = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9'];

// Convert English digits to Persian digits
function toPersianDigits(num) {
    return num.toString().replace(/\d/g, d => PERSIAN_DIGITS[parseInt(d)]);
}

// Convert Persian digits to English digits
function toEnglishDigits(value) {
    if (value == null) return '';
    if (typeof value === 'boolean') return String(value);
    if (typeof value !== 'string') {
        try {
            value = String(value);
        } catch (e) {
            return String(value);
        }
    }
    const trans = { '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4', '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9' };
    return value.replace(/[۰-۹]/g, d => trans[d]);
}

// Helper: parse Persian digits in a string to English digits
function parsePersianDigits(value) {
    if (value == null) return '';
    return String(value).replace(/[۰-۹]/g, d => ({ '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4', '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9' }[d]));
}

// Helper: format a number string with thousands separators (English digits)
function formatWithSeparators(numStr) {
    if (!numStr) return '';
    // Remove any non-digit characters
    let clean = numStr.replace(/[^\d]/g, '');
    if (!clean) return '';
    // Handle negative numbers
    let isNegative = clean.startsWith('-');
    if (isNegative) clean = clean.slice(1);
    // Split into integer and decimal parts
    const parts = clean.split('.');
    let intPart = parts[0] || '0';
    let decPart = parts[1] || '';
    // Reverse and group by 3 digits
    let reversed = intPart.split('').reverse().join('');
    let grouped = '';
    for (let i = 0; i < reversed.length; i++) {
        if (i > 0 && i % 3 === 0) grouped = ',' + grouped;
        grouped = reversed[i] + grouped;
    }
    let result = grouped;
    if (decPart) result += '.' + decPart;
    if (isNegative) result = '-' + result;
    return result;
}

// Helper: format a number with Persian digits and thousands separators
function formatPersianWithSeparators(numStr) {
    // Convert Persian/English digits to English, format, then convert back to Persian
    let eng = parsePersianDigits(numStr);
    let formatted = formatWithSeparators(eng);
    // Convert English digits to Persian
    return formatted.replace(/[0-9]/g, d => PERSIAN_DIGITS[parseInt(d)]);
}

// Helper: get cursor position in input
function getCursorPosition(input) {
    if (input.selectionStart !== undefined) {
        return input.selectionStart;
    } else if (document.selection) {
        input.focus();
        const range = document.selection.createRange();
        const range2 = input.createTextRange();
        range2.moveToBookmark(range.getBookmark());
        const len = input.value.length;
        range2.collapse(true);
        const before = len - range2.text.length;
        return before;
    }
    return 0;
}

// Helper: set cursor position in input
function setCursorPosition(input, pos) {
    if (input.setSelectionRange) {
        input.focus();
        input.setSelectionRange(pos, pos);
    } else if (input.createTextRange) {
        const range = input.createTextRange();
        range.collapse(true);
        range.moveEnd('character', pos);
        range.moveStart('character', pos);
        range.select();
    }
}

// Helper: normalize total amount value for backend submission
function normalizeTotalAmountInput(input) {
    let value = input.value || '';
    // Remove thousands separators (commas)
    value = value.replace(/,/g, '');
    // Convert Persian digits to English
    value = value.replace(/[۰-۹]/g, d => ({ '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4', '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9' }[d]));
    // Remove any remaining non-numeric characters except leading minus
    value = value.replace(/[^\d-]/g, '');
    // Ensure only one minus at the start
    if (value.startsWith('--')) value = value.slice(1);
    // Trim trailing minus
    if (value === '-') value = '';
    return value;
// --- Live Formatting for Total Amount Field ---

// Live formatting handler for the total amount field
function initTotalAmountFormatter() {
    const amountInput = document.getElementById('total_amount');
    if (!amountInput) return; // Not on this page

    let compositionTime = null;

    // Handle compositionstart/compositionend for IME (mobile language input)
    amountInput.addEventListener('compositionstart', (e) => {
        compositionTime = Date.now();
    });
    amountInput.addEventListener('compositionend', (e) => {
        // After IME composition, format the value
        setTimeout(formatAmountOnInput, 100);
    });

    function formatAmountOnInput(e) {
        const input = e.target;
        let inputValue = input.value || '';

        // If composition is ongoing, skip
        if (compositionTime && Date.now() - compositionTime < 200) {
            return;
        }

        // Get raw value and cursor position before formatting
        const cursorPos = getCursorPosition(input);
        const selectionStart = input.selectionStart;
        const selectionEnd = input.selectionEnd;

        // Remove commas and non-numeric chars (keep digits and Persian digits)
        let rawValue = inputValue.replace(/[^\d۰-۹]/g, '');

        // Check if the value contains Persian digits or English digits
        const hasPersianDigits = /[۰-۹]/.test(rawValue);
        const hasEnglishDigits = /[0-9]/.test(rawValue);

        // If it has Persian digits, convert to English for processing
        if (hasPersianDigits) {
            rawValue = rawValue.replace(/[۰-۹]/g, d => ({ '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4', '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9' }[d]));
        }

        // If the value is empty or only a minus sign, allow it and don't format
        if (rawValue === '' || rawValue === '-') {
            // Reset cursor position and exit
            setCursorPosition(input, selectionStart || 0);
            input.value = rawValue;
            return;
        }

        // Parse the numeric value
        // Remove any thousand separators that might already be present
        rawValue = rawValue.replace(/,/g, '');

        // Get the integer part
        const intMatch = rawValue.match(/^-?\d*$/);
        
        // Format with thousands separators in English digits
        let englishFormatted;
        if (rawValue === '') {
            englishFormatted = '';
        } else {
            // Get absolute value and format
            const absValue = rawValue.replace('-', '');
            // Add thousands separators
            let absEnglish = absValue;
            let parts = absEnglish.split('.');
            let intPart = parts[0] || '0';
            let decPart = parts[1] || '';
            
            // Reverse and group by 3
            let reversed = intPart.split('').reverse().join('');
            let grouped = '';
            for (let i = 0; i < reversed.length; i++) {
                if (i > 0 && i % 3 === 0) grouped = ',' + grouped;
                grouped = reversed[i] + grouped;
            }
            
            englishFormatted = grouped;
            if (decPart) englishFormatted += '.' + decPart;
            if (rawValue.startsWith('-')) englishFormatted = '-' + englishFormatted;
        }

        // Convert English digits to Persian digits
        let displayValue = toPersianDigits(englishFormatted);

        // Preserve cursor position logic
        let newCursorPos = cursorPos;

        // If the value changed, adjust cursor position
        if (inputValue !== displayValue) {
            // Determine if cursor was at end of number
            const wasAtEnd = (selectionEnd >= inputValue.length - 1);
            
            if (wasAtEnd) {
                // Keep cursor at end of new value
                newCursorPos = displayValue.length;
            } else {
                // Try to preserve position relative to the start
                const relativePos = selectionStart / Math.max(1, inputValue.length);
                newCursorPos = Math.round(relativePos * Math.max(1, displayValue.length));
                // Clamp to valid range
                newCursorPos = Math.max(0, Math.min(newCursorPos, displayValue.length));
            }
        }

        // Set the formatted value
        input.value = displayValue;

        // Set cursor position with a small delay to allow DOM update
        setTimeout(() => {
            setCursorPosition(input, newCursorPos);
        }, 0);
    }

    // Handle input events
    amountInput.addEventListener('input', formatAmountOnInput);

    // Handle paste events
    amountInput.addEventListener('paste', function(e) {
        const input = e.target;
        // Prevent the default paste and handle it
        setTimeout(formatAmountOnInput, 50);
    });

    // Initialize on page load - format any existing value
    setTimeout(formatAmountOnInput, 50);
}

// Integrate with DOMContentLoaded - call initTotalAmountFormatter
document.addEventListener('DOMContentLoaded', function() {
    // ... existing code ...
    initTotalAmountFormatter();
});
}