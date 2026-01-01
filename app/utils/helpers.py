import os


# Allowed image extensions for upload
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}



def allowed_file(filename, file_type='image'):
    """
    Check if file has allowed extension.
    
    Args:
        filename: Name of the file
        file_type: 'image'
    
    Returns:
        bool: True if file extension is allowed
    """
    if '.' not in filename:
        return False
    
    extension = filename.rsplit('.', 1)[1].lower()
    
    if file_type == 'image':
        return extension in ALLOWED_IMAGE_EXTENSIONS
    else:
        return False


def allowed_image_file(filename):
    """Check if file is an allowed image."""
    return allowed_file(filename, file_type='image')


def get_file_extension(filename):
    """Get file extension from filename."""
    return filename.rsplit('.', 1)[1].lower() if '.' in filename else ''


def ensure_directory_exists(directory):
    """Create directory if it doesn't exist."""
    if not os.path.exists(directory):
        os.makedirs(directory)