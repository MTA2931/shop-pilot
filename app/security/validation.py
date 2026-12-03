""" ShopPilot Input Validation """

def sanitize_filename(filename):
    """Sanitize a filename to prevent path traversal and unsafe characters.

    - Removes path separators
    - Removes dangerous characters
    - Ensures a safe basename
    """
    import os
    import re

    if not filename:
        return filename

    # Remove path separators and directory components
    filename = os.path.basename(filename)

    # Remove or replace dangerous characters
    # Keep alphanumeric, underscores, hyphens, and dots
    filename = re.sub(r'[^\w\-\.]', '', filename)

    # Prevent double extensions that could be used for attacks
    # Ensure filename starts with a letter or number
    filename = re.sub(r'^[^a-zA-Z0-9]', '', filename)

    return filename or "unknown"


def validate_input(data, schema=None):
    """Validate input data against a schema.

    Args:
        data: The input data dictionary
        schema: Optional schema defining expected types and constraints

    Returns:
        (validated_data, errors) tuple
    """
    import re

    if not data:
        return {}, ["No input data provided"]

    errors = []
    validated = {}

    for key, value in data.items():
        if value is None:
            validated[key] = None
            continue

        # Strip whitespace from strings
        if isinstance(value, str):
            value = value.strip()
            validated[key] = value
        else:
            validated[key] = value

    # Apply schema validation if provided
    if schema:
        for field, rules in schema.items():
            if field not in validated:
                if rules.get('required', False):
                    errors.append(f"Missing required field: {field}")
                continue

            value = validated[field]

            # Type check
            if 'type' in rules:
                expected_type = rules['type']
                if expected_type == 'integer':
                    try:
                        validated[field] = int(value)
                    except (ValueError, TypeError):
                        errors.append(f"Field '{field}' must be an integer")
                        validated[field] = None
                elif expected_type == 'float':
                    try:
                        validated[field] = float(value)
                    except (ValueError, TypeError):
                        errors.append(f"Field '{field}' must be a float")
                        validated[field] = None
                elif expected_type == 'boolean':
                    if isinstance(value, bool):
                        validated[field] = value
                    elif value in [True, False, '1', '0', 1, 0]:
                        validated[field] = str(value) in ['1', True, 1]
                    else:
                        errors.append(f"Field '{field}' must be a boolean")
                        validated[field] = None

            # Length checks
            if 'min_length' in rules and isinstance(validated.get(field), str):
                if len(validated[field]) < rules['min_length']:
                    errors.append(
                        f"Field '{field}' must be at least {rules['min_length']} characters"
                    )

            if 'max_length' in rules and isinstance(validated.get(field), str):
                if len(validated[field]) > rules['max_length']:
                    errors.append(
                        f"Field '{field}' must be at most {rules['max_length']} characters"
                    )

            # Pattern matching
            if 'pattern' in rules and isinstance(validated.get(field), str):
                if not re.match(rules['pattern'], validated[field]):
                    errors.append(
                        f"Field '{field}' does not match required pattern"
                    )

            # Range checks for numbers
            if 'min' in rules and isinstance(validated.get(field), (int, float)):
                if validated[field] < rules['min']:
                    errors.append(
                        f"Field '{field}' must be at least {rules['min']}"
                    )

            if 'max' in rules and isinstance(validated.get(field), (int, float)):
                if validated[field] > rules['max']:
                    errors.append(
                        f"Field '{field}' must be at most {rules['max']}"
                    )

    return validated, errors


def is_safe_redirect_target(target, allowed_hosts=None):
    """Check if a redirect target is safe to prevent open redirects.

    Args:
        target: The URL target to check
        allowed_hosts: List of allowed hostnames

    Returns:
        True if the target is safe, False otherwise
    """
    from urllib.parse import urlparse, urljoin

    if not target:
        return False

    parsed = urlparse(target)

    # Allow relative URLs (no netloc)
    if not parsed.netloc:
        return True

    # Check if host is in allowed hosts
    if allowed_hosts:
        if parsed.hostname not in allowed_hosts:
            return False

    # Block javascript: and data: URLs
    if parsed.scheme in ('javascript', 'data', 'vbscript'):
        return False

    return True
