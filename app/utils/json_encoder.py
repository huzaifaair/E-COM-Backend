"""
JSON Encoder for MongoDB Documents
Handles ObjectId, datetime, Decimal and other non-serializable types
"""

import json
from bson import ObjectId
from datetime import datetime, date
from decimal import Decimal
from typing import Any, Union, Dict, List


def serialize_document(doc: Any) -> Any:
    """
    Convert MongoDB document to JSON serializable format
    
    Args:
        doc: MongoDB document (dict, list, or single value)
    
    Returns:
        JSON serializable data
    """
    if doc is None:
        return None
    
    # Handle lists
    if isinstance(doc, list):
        return [serialize_document(item) for item in doc]
    
    # Handle dictionaries
    if isinstance(doc, dict):
        result = {}
        for key, value in doc.items():
            result[key] = serialize_value(value)
        return result
    
    # Handle single values
    return serialize_value(doc)


def serialize_value(value: Any) -> Any:
    """
    Convert a single value to JSON serializable format
    
    Args:
        value: Any value that might need serialization
    
    Returns:
        JSON serializable value
    """
    # Handle ObjectId
    if isinstance(value, ObjectId):
        return str(value)
    
    # Handle datetime
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    
    # Handle Decimal
    if isinstance(value, Decimal):
        return float(value)
    
    # Handle dictionaries recursively
    if isinstance(value, dict):
        return serialize_document(value)
    
    # Handle lists recursively
    if isinstance(value, list):
        return [serialize_value(item) for item in value]
    
    # Handle tuples
    if isinstance(value, tuple):
        return [serialize_value(item) for item in value]
    
    # Handle sets
    if isinstance(value, set):
        return [serialize_value(item) for item in value]
    
    # Handle binary data (convert to base64 or string)
    if isinstance(value, bytes):
        try:
            return value.decode('utf-8')
        except:
            return str(value)
    
    # Return other types as-is (int, float, str, bool, None)
    return value


class MongoJSONEncoder(json.JSONEncoder):
    """
    Custom JSON Encoder for Flask applications
    Can be used with: app.json_encoder = MongoJSONEncoder
    """
    
    def default(self, obj: Any) -> Any:
        """
        Override JSONEncoder.default for MongoDB types
        
        Args:
            obj: Object to encode
        
        Returns:
            JSON serializable representation
        """
        # Handle ObjectId
        if isinstance(obj, ObjectId):
            return str(obj)
        
        # Handle datetime
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        
        # Handle Decimal
        if isinstance(obj, Decimal):
            return float(obj)
        
        # Handle bytes
        if isinstance(obj, bytes):
            try:
                return obj.decode('utf-8')
            except:
                return str(obj)
        
        # Handle sets
        if isinstance(obj, set):
            return list(obj)
        
        # Let the base class default method raise the TypeError
        return super().default(obj)


def mongo_to_dict(obj: Any, exclude_fields: List[str] = None) -> Dict:
    """
    Convert MongoDB document to dictionary with serialized values
    
    Args:
        obj: MongoDB document
        exclude_fields: List of field names to exclude
    
    Returns:
        Dictionary with serialized values
    """
    if exclude_fields is None:
        exclude_fields = []
    
    if isinstance(obj, list):
        return [mongo_to_dict(item, exclude_fields) for item in obj]
    
    if isinstance(obj, dict):
        result = {}
        for key, value in obj.items():
            if key in exclude_fields:
                continue
            result[key] = mongo_to_dict(value, exclude_fields)
        return result
    
    return serialize_value(obj)


def get_object_id(value: Union[str, ObjectId]) -> ObjectId:
    """
    Safely convert string to ObjectId
    
    Args:
        value: String or ObjectId
    
    Returns:
        ObjectId instance
    
    Raises:
        ValueError: If value is not a valid ObjectId string
    """
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(value)
    except:
        raise ValueError(f"Invalid ObjectId: {value}")


def is_valid_object_id(value: str) -> bool:
    """
    Check if string is a valid ObjectId
    
    Args:
        value: String to check
    
    Returns:
        bool: True if valid ObjectId
    """
    try:
        ObjectId(value)
        return True
    except:
        return False


# Short alias for common use
serialize = serialize_document

# Export commonly used functions
__all__ = [
    'serialize_document',
    'serialize_value',
    'MongoJSONEncoder',
    'mongo_to_dict',
    'get_object_id',
    'is_valid_object_id',
    'serialize'
]