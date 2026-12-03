""" ShopPilot File Security """


import os
import mimetypes
from werkzeug.utils import secure_filename

# Allowed file extensions for uploads
ALLOWED_EXTENSIONS = {
    'image': {'png', 'jpg', 'jpeg', 'gif', 'svg', 'webp'},
    'document': {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'txt'},
    'archive': {'zip', 'tar', 'gz', 'rar'},
}

# Maximum file sizes (in bytes)
MAX_FILE_SIZES = {
    'image': 5 * 1024 * 1024,  # 5MB
    'document': 10 * 1024 * 1024,  # 10MB
    'archive': 20 * 1024 * 1024,  # 20MB
}


def allowed_file(filename, extension_set='image'):
    """Check if a file has an allowed extension.

    Args:
        filename: The filename to check
        extension_set: The category of extensions to check against ('image', 'document', 'archive')

    Returns:
        True if the file extension is allowed, False otherwise
    """
    if not filename:
        return False

    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    allowed = ALLOWED_EXTENSIONS.get(extension_set, set())
    return ext in allowed


def validate_file_upload(file_storage, allowed_types=None, max_size=None):
    """Validate an uploaded file storage object.

    Args:
        file_storage: The Werkzeug FileStorage object
        allowed_types: List of allowed MIME types
        max_size: Maximum allowed size in bytes

    Returns:
        (is_valid, error_message, safe_filename) tuple
    """
    if not file_storage or not file_storage.filename:
        return False, "No file provided", None

    filename = file_storage.filename

    # Check if file has a valid extension
    if not allowed_file(filename):
        return False, "File type not allowed", None

    # Check MIME type if allowed_types is specified
    if allowed_types:
        mime_type = file_storage.mimetype
        if mime_type not in allowed_types:
            return False, f"MIME type {mime_type} not allowed", None

    # Check file size
    file_storage.seek(0, 2)  # Seek to end
    file_size = file_storage.tell()
    file_storage.seek(0)  # Reset to beginning

    if max_size and file_size > max_size:
        return False, f"File size exceeds maximum of {max_size // (1024 * 1024)}MB", None

    if max_size is None:
        # Use default max sizes based on extension
        ext = filename.rsplit('.', 1)[-1].lower()
        if ext in MAX_FILE_SIZES.get('image', {}):
            if file_size > MAX_FILE_SIZES['image']:
                return False, f"File size exceeds maximum of 5MB for images", None
        elif ext in MAX_FILE_SIZES.get('document', {}):
            if file_size > MAX_FILE_SIZES['document']:
                return False, f"File size exceeds maximum of 10MB for documents", None

    # Generate secure filename
    safe_name = secure_filename(filename)

    if not safe_name:
        return False, "Could not generate safe filename", None

    return True, None, safe_name


def safe_path(directory, filename):
    """Generate a safe file path to prevent path traversal attacks.

    Args:
        directory: The base directory for the file
        filename: The filename (will be sanitized)

    Returns:
        Safe absolute path, or None if the path is unsafe
    """
    # Sanitize the filename
    safe_filename = sanitize_filename(filename)

    if not safe_filename:
        return None

    # Join the directory with the safe filename
    base_dir = os.path.realpath(directory)
    file_path = os.path.join(base_dir, safe_filename)

    # Realpath to resolve any .. or symlinks
    real_path = os.path.realpath(file_path)

    # Ensure the real path is within the base directory
    if not real_path.startswith(base_dir + os.sep) and real_path != base_dir:
        return None  # Path traversal detected

    return real_path


def delete_file_safely(file_path):
    """Delete a file safely, preventing path traversal.

    Args:
        file_path: The path to the file to delete

    Returns:
        True if deleted successfully, False otherwise
    """
    # Resolve the path and ensure it's safe
    real_path = os.path.realpath(file_path)

    # Check that the path is within allowed directories
    allowed_dirs = [
        os.path.realpath('instance'),
        os.path.realpath('instance/uploads') if os.path.exists('instance/uploads') else '',
    ]

    # Remove trailing slashes for comparison
    real_path = real_path.rstrip(os.sep)
    for allowed_dir in allowed_dirs:
        allowed_dir = allowed_dir.rstrip(os.sep)
        if not allowed_dir:
            continue
        if real_path.startswith(allowed_dir + os.sep) or real_path == allowed_dir:
            try:
                os.remove(real_path)
                return True
            except (OSError, PermissionError):
                return False

    return False  # Path outside allowed directories


def get_file_mime_type(file_path):
    """Get the MIME type of a file securely.

    Args:
        file_path: The path to the file

    Returns:
        MIME type string, or None if cannot determine
    """
    # Use python-magic or mimetypes as fallback
    mime_type, _ = mimetypes.guess_type(file_path)
    return mime_type


def scan_file_for_path_traversal(file_path):
    """Scan a file path for path traversal patterns.

    Args:
        file_path: The file path to scan

    Returns:
        True if the path contains traversal patterns, False otherwise
    """
    import re

    traversal_patterns = [
        r'\.\.',  # Parent directory references
        r'/\.',   # Directory traversal
        r'\\\\',  # Windows backslash traversal
    ]

    path_str = str(file_path)
    for pattern in traversal_patterns:
        if re.search(pattern, path_str):
            return True

    return False
