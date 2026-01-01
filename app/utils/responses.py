from flask import jsonify
from typing import Any, Dict
from .json_encoder import serialize_document  # ✅ Yehi sahi hai ab


def success_response(message: str, data: Any = None, status_code: int = 200):
    """Standard success response format."""
    response = {
        "success": True,
        "message": message
    }

    if data is not None:
        response["data"] = serialize_document(data)

    return jsonify(response), status_code


def error_response(message: str, errors: Any = None, status_code: int = 400):
    """Standard error response format."""
    response = {
        "success": False,
        "message": message
    }

    if errors is not None:
        response["errors"] = serialize_document(errors)

    return jsonify(response), status_code


def paginated_response(message: str, data: Any, pagination: Dict[str, Any],
                      status_code: int = 200):
    """Response format for paginated results."""
    response = {
        "success": True,
        "message": message,
        "data": serialize_document(data),
        "pagination": pagination
    }

    return jsonify(response), status_code