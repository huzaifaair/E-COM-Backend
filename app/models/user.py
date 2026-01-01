from datetime import datetime
from enum import Enum


class Role(Enum):
    ADMIN = "ADMIN"
    SELLER = "SELLER"
    USER = "USER"

class User:
    def __init__(self, name, email, password_hash, role=Role.SELLER):
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.role = role
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    @staticmethod
    def from_dict(data):
        return User(
            name=data['name'],
            email=data['email'],
            password_hash=data['password_hash'],
            role=Role(data.get('role', 'SELLER'))
        )

    def to_dict(self):
        return {
            'id': str(self._id) if hasattr(self, '_id') else None,
            'name': self.name,
            'email': self.email,
            'role': self.role.value,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

    def to_mongo_dict(self):
        return {
            'name': self.name,
            'email': self.email,
            'password_hash': self.password_hash,
            'role': self.role.value,  # Convert Enum to string for Mongo
            'created_at': self.created_at,
            'updated_at': self.updated_at,
        }
