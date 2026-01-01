from flask import Blueprint, request
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity
)
from bson import ObjectId 
from app.extensions import db, bcrypt
from app.models.user import User, Role
from app.schemas.marshmallow_schemas import UserRegisterSchema, UserLoginSchema
from app.utils.responses import success_response, error_response
from app.utils.validators import validate_email

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    schema = UserRegisterSchema()
    errors = schema.validate(request.get_json())
    if errors:
        return error_response("Validation error", errors, 400)

    data = request.get_json()
    if not validate_email(data['email']):
        return error_response("Invalid email format", {}, 400)

    # Check if user exists
    existing = db.db.users.find_one({'email': data['email']})
    if existing:
        return error_response("User already exists", {}, 409)

    # Hash password
    hashed = bcrypt.generate_password_hash(data['password']).decode('utf-8')

    user = User(
        name=data['name'],
        email=data['email'],
        password_hash=hashed,
        role=Role(data.get('role', 'SELLER'))
    )

    result = db.db.users.insert_one(user.to_mongo_dict())
    user._id = result.inserted_id

    access_token = create_access_token(identity=str(user._id))
    refresh_token = create_refresh_token(identity=str(user._id))

    return success_response("User registered successfully", {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }, 201)


@auth_bp.route('/login', methods=['POST'])
def login():
    schema = UserLoginSchema()
    errors = schema.validate(request.get_json())
    if errors:
        return error_response("Validation error", errors, 400)

    data = request.get_json()
    user_doc = db.db.users.find_one({'email': data['email']})
    if not user_doc or not bcrypt.check_password_hash(
        user_doc['password_hash'], data['password']
    ):
        return error_response("Invalid credentials", {}, 401)

    user = User.from_dict(user_doc)
    user._id = user_doc['_id']

    access_token = create_access_token(identity=str(user._id))
    refresh_token = create_refresh_token(identity=str(user._id))

    return success_response("Login successful", {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    })


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    user_id = get_jwt_identity()

    # ✅ Correct way to convert JWT identity back to ObjectId
    try:
        user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})
    except Exception:
        return error_response("Invalid user ID", {}, 400)

    if not user_doc:
        return error_response("User not found", {}, 404)

    user = User.from_dict(user_doc)
    user._id = user_doc['_id']

    return success_response("User profile", {'user': user.to_dict()})