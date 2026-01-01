import re
from typing import Optional


def validate_email(email: str) -> bool:
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password_strength(password: str) -> dict:
    """Validate password strength and return requirements."""
    requirements = {
        'length': len(password) >= 8,
        'uppercase': bool(re.search(r'[A-Z]', password)),
        'lowercase': bool(re.search(r'[a-z]', password)),
        'digit': bool(re.search(r'\d', password)),
        'special': bool(re.search(r'[!@#$%^&*(),.?":{}|<>]', password))
    }

    requirements['valid'] = all(requirements.values())
    return requirements


def validate_sku(sku: str) -> bool:
    """Validate SKU format (alphanumeric, hyphens, underscores)."""
    pattern = r'^[A-Za-z0-9_-]+$'
    return re.match(pattern, sku) is not None


def sanitize_string(text: str, max_length: Optional[int] = None) -> str:
    """Sanitize string input."""
    if not text:
        return ""

    # Remove leading/trailing whitespace
    text = text.strip()

    # Limit length if specified
    if max_length and len(text) > max_length:
        text = text[:max_length]

    # Remove potentially dangerous characters (basic sanitization)
    text = re.sub(r'[<>]', '', text)

    return text