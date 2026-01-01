from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.user import User
from app.utils.responses import success_response, error_response
from app.utils.json_encoder import serialize_document
from bson.objectid import ObjectId
from datetime import datetime, timedelta

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')

def check_admin(user_id):
    """Check if user is ADMIN"""
    try:
        user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})
        return user_doc and user_doc.get('role') == 'ADMIN'
    except:
        return False


def safe_round(value, decimals=2):
    """Safely round values that might be None"""
    if value is None:
        return 0.0
    try:
        return round(float(value), decimals)
    except (TypeError, ValueError):
        return 0.0

# @admin_bp.route('/users', methods=['GET'])
# @jwt_required()
# def list_users():
#     """List all users (Admin only)."""
#     user_id = get_jwt_identity()
#     user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})

#     if not user_doc or user_doc.get('role') != 'ADMIN':
#         return error_response("Access denied", {}, 403)

#     try:
#         users = []
#         for doc in db.db.users.find():
#             user = User.from_dict(doc)
#             user._id = doc['_id']
#             users.append(user.to_dict())

#         return success_response("Users retrieved successfully", {'users': serialize_document(users)})

#     except Exception as e:
#         return error_response("Failed to get users", {'error': str(e)}, 500)

# Temporary fix - admin.py mein direct MongoDB data use karein
@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def list_users():
    """List all users (Admin only)."""
    user_id = get_jwt_identity()
    user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})

    if not user_doc or user_doc.get('role') != 'ADMIN':
        return error_response("Access denied", {}, 403)

    try:
        users = []
        for doc in db.db.users.find({}, {'password_hash': 0}):  # Exclude password hash
            # Directly format the document without User model
            user_data = {
                'id': str(doc['_id']),
                'email': doc.get('email', ''),
                'name': doc.get('name', ''),
                'role': doc.get('role', 'USER'),
                'created_at': doc.get('created_at', datetime.utcnow()).isoformat(),
                'updated_at': doc.get('updated_at', datetime.utcnow()).isoformat()
            }
            users.append(user_data)

        return success_response("Users retrieved successfully", {'users': users})

    except Exception as e:
        return error_response("Failed to get users", {'error': str(e)}, 500)


@admin_bp.route('/users/<user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """Update user role or status (Admin only)."""
    current_user_id = get_jwt_identity()
    current_user_doc = db.db.users.find_one({'_id': ObjectId(current_user_id)})

    if not current_user_doc or current_user_doc.get('role') != 'ADMIN':
        return error_response("Access denied", {}, 403)

    data = request.get_json() or {}
    allowed_fields = ['role']
    update_data = {k: v for k, v in data.items() if k in allowed_fields}

    if not update_data:
        return error_response("No valid fields to update", {}, 400)

    try:
        result = db.db.users.update_one(
            {'_id': ObjectId(user_id)},
            {'$set': update_data}
        )

        if result.matched_count == 0:
            return error_response("User not found", {}, 404)

        return success_response("User updated successfully", {})

    except Exception as e:
        return error_response("Failed to update user", {'error': str(e)}, 500)


@admin_bp.route('/users/<user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    """Delete user (Admin only)."""
    current_user_id = get_jwt_identity()
    current_user_doc = db.db.users.find_one({'_id': ObjectId(current_user_id)})

    if not current_user_doc or current_user_doc.get('role') != 'ADMIN':
        return error_response("Access denied", {}, 403)

    try:
        result = db.db.users.delete_one({'_id': ObjectId(user_id)})

        if result.deleted_count == 0:
            return error_response("User not found", {}, 404)

        return success_response("User deleted successfully", {})

    except Exception as e:
        return error_response("Failed to delete user", {'error': str(e)}, 500)


@admin_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_analytics():
    """Get comprehensive analytics data (Admin only)."""
    user_id = get_jwt_identity()
    user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})

    if not user_doc or user_doc.get('role') != 'ADMIN':
        return error_response("Access denied", {}, 403)

    try:
        # Overview Statistics
        total_predictions = db.db.prediction_history.count_documents({})
        total_users = db.db.users.count_documents({})
        sellers_count = db.db.users.count_documents({'role': 'SELLER'})
        admins_count = db.db.users.count_documents({'role': 'ADMIN'})

        # Today's predictions
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_predictions = db.db.prediction_history.count_documents({
            'created_at': {'$gte': today_start}
        })

        # This week's predictions
        week_start = datetime.utcnow() - timedelta(days=7)
        week_predictions = db.db.prediction_history.count_documents({
            'created_at': {'$gte': week_start}
        })

        # Average predicted price - SAFELY handle None values
        avg_price_result = db.db.prediction_history.aggregate([
            {'$match': {'predicted_price': {'$ne': None, '$exists': True}}},
            {'$group': {'_id': None, 'avg_price': {'$avg': '$predicted_price'}}}
        ])
        avg_price_data = list(avg_price_result)
        avg_price = avg_price_data[0]['avg_price'] if avg_price_data else 0

        # Most Popular Products (Top 10) - FIXED for None values
        popular_pipeline = [
            {'$match': {'product_name': {'$ne': None, '$exists': True}}},
            {'$group': {
                '_id': '$product_name',
                'search_count': {'$sum': 1},
                'avg_price': {'$avg': '$predicted_price'},
                'min_price': {'$min': '$predicted_price'},
                'max_price': {'$max': '$predicted_price'}
            }},
            {'$sort': {'search_count': -1}},
            {'$limit': 10}
        ]
        popular_products = list(db.db.prediction_history.aggregate(popular_pipeline))

        # Recent Predictions (Last 10)
        recent_predictions = list(db.db.prediction_history.find()
                                 .sort('created_at', -1)
                                 .limit(10))

        # User Activity (Last 7 days)
        activity_pipeline = [
            {
                '$match': {
                    'created_at': {'$gte': week_start}
                }
            },
            {
                '$group': {
                    '_id': {
                        '$dateToString': {
                            'format': '%Y-%m-%d',
                            'date': '$created_at'
                        }
                    },
                    'daily_predictions': {'$sum': 1},
                    'unique_users': {'$addToSet': '$user_id'}
                }
            },
            {'$sort': {'_id': 1}}
        ]
        user_activity = list(db.db.prediction_history.aggregate(activity_pipeline))

        # Price Range Analysis - FIXED for None values
        price_pipeline = [
            {'$match': {'predicted_price': {'$ne': None, '$exists': True}}},
            {
                '$group': {
                    '_id': None,
                    'min_price': {'$min': '$predicted_price'},
                    'max_price': {'$max': '$predicted_price'},
                    'avg_price': {'$avg': '$predicted_price'}
                }
            }
        ]
        price_stats = list(db.db.prediction_history.aggregate(price_pipeline))
        price_stats = price_stats[0] if price_stats else {}

        # Format the results with SAFE rounding
        result = {
            'overview': {
                'total_predictions': total_predictions,
                'total_users': total_users,
                'today_predictions': today_predictions,
                'week_predictions': week_predictions,
                'average_predicted_price': safe_round(avg_price)
            },
            'user_breakdown': {
                'sellers': sellers_count,
                'admins': admins_count,
                'regular_users': total_users - (sellers_count + admins_count)
            },
            'popular_products': serialize_document([{
                'product_name': item['_id'],
                'search_count': item['search_count'],
                'average_price': safe_round(item['avg_price']),
                'price_range': {
                    'min': safe_round(item['min_price']),
                    'max': safe_round(item['max_price'])
                }
            } for item in popular_products]),
            'recent_predictions': serialize_document(recent_predictions),
            'user_activity': serialize_document([{
                'date': item['_id'],
                'predictions': item['daily_predictions'],
                'unique_users': len(item['unique_users'])
            } for item in user_activity]),
            'price_statistics': {
                'min_price': safe_round(price_stats.get('min_price')),
                'max_price': safe_round(price_stats.get('max_price')),
                'average_price': safe_round(price_stats.get('avg_price'))
            }
        }

        return success_response("Analytics retrieved successfully", result)

    except Exception as e:
        return error_response("Failed to get analytics", {'error': str(e)}, 500)


@admin_bp.route('/predictions', methods=['GET'])
@jwt_required()
def get_prediction_history():
    """Get prediction history with pagination (Admin only)."""
    user_id = get_jwt_identity()
    user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})

    if not user_doc or user_doc.get('role') != 'ADMIN':
        return error_response("Access denied", {}, 403)

    try:
        # Pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        skip = (page - 1) * per_page

        # Get predictions with pagination
        predictions = list(db.db.prediction_history.find()
                          .sort('created_at', -1)
                          .skip(skip)
                          .limit(per_page))

        # Total count for pagination
        total_count = db.db.prediction_history.count_documents({})

        # Get user details for each prediction
        enhanced_predictions = []
        for prediction in predictions:
            user_data = db.db.users.find_one({'_id': ObjectId(prediction['user_id'])})
            enhanced_prediction = serialize_document(prediction)
            enhanced_prediction['user_email'] = user_data.get('email', 'Unknown') if user_data else 'Unknown'
            enhanced_prediction['user_name'] = user_data.get('name', 'Unknown') if user_data else 'Unknown'
            enhanced_predictions.append(enhanced_prediction)

        pagination_data = {
            'page': page,
            'per_page': per_page,
            'total': total_count,
            'pages': (total_count + per_page - 1) // per_page
        }

        return success_response(
            "Prediction history retrieved successfully",
            {
                'predictions': enhanced_predictions,
                'pagination': pagination_data
            }
        )

    except Exception as e:
        return error_response("Failed to get prediction history", {'error': str(e)}, 500)


@admin_bp.route('/most-searched', methods=['GET'])
@jwt_required()
def get_most_searched_products():
    """Get most frequently searched products (Admin only)."""
    user_id = get_jwt_identity()
    user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})

    if not user_doc or user_doc.get('role') != 'ADMIN':
        return error_response("Access denied", {}, 403)

    try:
        pipeline = [
            {'$match': {'product_name': {'$ne': None, '$exists': True}}},
            {
                '$group': {
                    '_id': '$product_name',
                    'search_count': {'$sum': 1},
                    'average_price': {'$avg': '$predicted_price'},
                    'last_searched': {'$max': '$created_at'},
                    'unique_users': {'$addToSet': '$user_id'}
                }
            },
            {'$sort': {'search_count': -1}},
            {'$limit': 15}
        ]

        most_searched = list(db.db.prediction_history.aggregate(pipeline))

        formatted_results = []
        for item in most_searched:
            formatted_results.append({
                'product_name': item['_id'],
                'search_count': item['search_count'],
                'average_price': safe_round(item['average_price']),
                'last_searched': item['last_searched'],
                'unique_users_count': len(item['unique_users'])
            })

        return success_response(
            "Most searched products retrieved successfully",
            serialize_document(formatted_results)
        )

    except Exception as e:
        return error_response("Failed to get most searched products", {'error': str(e)}, 500)


@admin_bp.route('/user-stats', methods=['GET'])
@jwt_required()
def get_user_statistics():
    """Get detailed user statistics (Admin only)."""
    user_id = get_jwt_identity()
    user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})

    if not user_doc or user_doc.get('role') != 'ADMIN':
        return error_response("Access denied", {}, 403)

    try:
        # Basic user counts
        total_users = db.db.users.count_documents({})
        sellers_count = db.db.users.count_documents({'role': 'SELLER'})
        admins_count = db.db.users.count_documents({'role': 'ADMIN'})

        # Active users (users with predictions in last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        active_users = db.db.prediction_history.distinct('user_id', {
            'created_at': {'$gte': thirty_days_ago}
        })

        # Top users by prediction count - FIXED for None values
        user_activity_pipeline = [
            {'$match': {'predicted_price': {'$ne': None, '$exists': True}}},
            {
                '$group': {
                    '_id': '$user_id',
                    'prediction_count': {'$sum': 1},
                    'last_activity': {'$max': '$created_at'},
                    'total_predicted_value': {'$sum': '$predicted_price'}
                }
            },
            {'$sort': {'prediction_count': -1}},
            {'$limit': 10}
        ]

        top_users = list(db.db.prediction_history.aggregate(user_activity_pipeline))

        # Enhance with user details
        enhanced_top_users = []
        for user in top_users:
            user_data = db.db.users.find_one({'_id': ObjectId(user['_id'])})
            if user_data:
                avg_prediction = safe_round(user['total_predicted_value'] / user['prediction_count']) if user['prediction_count'] > 0 else 0
                enhanced_top_users.append({
                    'user_id': str(user['_id']),
                    'user_name': user_data.get('name', 'Unknown'),
                    'user_email': user_data.get('email', 'Unknown'),
                    'prediction_count': user['prediction_count'],
                    'last_activity': user['last_activity'],
                    'total_predicted_value': safe_round(user['total_predicted_value']),
                    'average_prediction_value': avg_prediction
                })

        stats = {
            'total_users': total_users,
            'user_breakdown': {
                'sellers': sellers_count,
                'admins': admins_count,
                'regular_users': total_users - (sellers_count + admins_count)
            },
            'active_users_last_30_days': len(active_users),
            'top_active_users': serialize_document(enhanced_top_users)
        }

        return success_response("User statistics retrieved successfully", stats)

    except Exception as e:
        return error_response("Failed to get user statistics", {'error': str(e)}, 500)


@admin_bp.route('/price-trends', methods=['GET'])
@jwt_required()
def get_price_trends():
    """Get price trends and analysis (Admin only)."""
    user_id = get_jwt_identity()
    user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})

    if not user_doc or user_doc.get('role') != 'ADMIN':
        return error_response("Access denied", {}, 403)

    try:
        # Products with highest average price - FIXED for None values
        high_price_pipeline = [
            {'$match': {'product_name': {'$ne': None, '$exists': True}, 'predicted_price': {'$ne': None, '$exists': True}}},
            {
                '$group': {
                    '_id': '$product_name',
                    'average_price': {'$avg': '$predicted_price'},
                    'prediction_count': {'$sum': 1}
                }
            },
            {'$match': {'prediction_count': {'$gt': 1}}},  # Only products with >1 predictions
            {'$sort': {'average_price': -1}},
            {'$limit': 10}
        ]

        high_price_products = list(db.db.prediction_history.aggregate(high_price_pipeline))

        # Products with lowest average price - FIXED for None values
        low_price_pipeline = [
            {'$match': {'product_name': {'$ne': None, '$exists': True}, 'predicted_price': {'$ne': None, '$exists': True}}},
            {
                '$group': {
                    '_id': '$product_name',
                    'average_price': {'$avg': '$predicted_price'},
                    'prediction_count': {'$sum': 1}
                }
            },
            {'$match': {'prediction_count': {'$gt': 1}, 'average_price': {'$gt': 0}}},
            {'$sort': {'average_price': 1}},
            {'$limit': 10}
        ]

        low_price_products = list(db.db.prediction_history.aggregate(low_price_pipeline))

        # Price distribution - FIXED for None values
        price_distribution_pipeline = [
            {'$match': {'predicted_price': {'$ne': None, '$exists': True}}},
            {
                '$bucket': {
                    'groupBy': '$predicted_price',
                    'boundaries': [0, 100, 500, 1000, 2000, 5000, 10000],
                    'default': '10000+',
                    'output': {
                        'count': {'$sum': 1},
                        'avg_price': {'$avg': '$predicted_price'}
                    }
                }
            }
        ]

        price_distribution = list(db.db.prediction_history.aggregate(price_distribution_pipeline))

        result = {
            'highest_priced_products': serialize_document([{
                'product_name': item['_id'],
                'average_price': safe_round(item['average_price']),
                'prediction_count': item['prediction_count']
            } for item in high_price_products]),
            'lowest_priced_products': serialize_document([{
                'product_name': item['_id'],
                'average_price': safe_round(item['average_price']),
                'prediction_count': item['prediction_count']
            } for item in low_price_products]),
            'price_distribution': serialize_document([{
                'price_range': item['_id'],
                'count': item['count'],
                'average_price': safe_round(item.get('avg_price'))
            } for item in price_distribution])
        }

        return success_response("Price trends retrieved successfully", result)

    except Exception as e:
        return error_response("Failed to get price trends", {'error': str(e)}, 500)