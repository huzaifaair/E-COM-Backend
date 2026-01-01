from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.utils.responses import success_response, error_response
from app.utils.json_encoder import serialize_document
from bson.objectid import ObjectId
from datetime import datetime, timedelta

user_history_bp = Blueprint('user_history', __name__, url_prefix='/api/user')

@user_history_bp.route('/my-predictions', methods=['GET'])
@jwt_required()
def get_my_predictions():
    """
    Get current user's prediction history
    Only accessible to SELLER and USER roles
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        # Pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        skip = (page - 1) * per_page
        
        # Get user's predictions with pagination
        predictions = list(db.db.prediction_history.find({'user_id': user_id})
                          .sort('created_at', -1)
                          .skip(skip)
                          .limit(per_page))
        
        # Total count for pagination
        total_count = db.db.prediction_history.count_documents({'user_id': user_id})
        
        # Format predictions for response
        formatted_predictions = []
        for prediction in predictions:
            formatted_prediction = {
                'prediction_id': str(prediction['_id']),
                'product_name': prediction.get('product_info', {}).get('name', 'Unknown Product'),
                'product_category': prediction.get('product_info', {}).get('category', 'General'),
                'confidence_score': prediction.get('product_info', {}).get('confidence', 0),
                'market_analysis': {
                    'total_products_found': prediction.get('market_data', {}).get('total_products_found', 0),
                    'average_price': prediction.get('market_data', {}).get('average_price', 0),
                    'price_range': prediction.get('market_data', {}).get('price_range', [0, 0]),
                    'sources_analyzed': prediction.get('market_data', {}).get('sources', [])
                },
                'price_recommendation': {
                    'recommended_price': prediction.get('price_recommendation', {}).get('recommended_price', 0),
                    'your_costs': prediction.get('user_costs', {}).get('total', 0),
                    'potential_profit': prediction.get('price_recommendation', {}).get('potential_profit', 0),
                    'profit_percentage': prediction.get('price_recommendation', {}).get('profit_percentage', 0),
                    'confidence': prediction.get('price_recommendation', {}).get('confidence', 'Low')
                },
                'competitive_analysis': {
                    'cheaper_competitors': prediction.get('price_recommendation', {}).get('cheaper_competitors', 0),
                    'expensive_competitors': prediction.get('price_recommendation', {}).get('expensive_competitors', 0),
                    'competitiveness': prediction.get('price_recommendation', {}).get('competitiveness', 'Unknown')
                },
                'created_at': prediction.get('created_at', datetime.utcnow()),
                'analysis_source': prediction.get('product_info', {}).get('ai_analysis_source', 'Imagga AI')
            }
            formatted_predictions.append(formatted_prediction)
        
        pagination_data = {
            'page': page,
            'per_page': per_page,
            'total': total_count,
            'pages': (total_count + per_page - 1) // per_page
        }
        
        return success_response(
            "Your prediction history retrieved successfully",
            {
                'predictions': serialize_document(formatted_predictions),
                'pagination': pagination_data,
                'summary': {
                    'total_predictions': total_count,
                    'first_prediction': formatted_predictions[0]['created_at'] if formatted_predictions else None,
                    'last_prediction': formatted_predictions[-1]['created_at'] if formatted_predictions else None
                }
            }
        )
        
    except Exception as e:
        return error_response("Failed to get your prediction history", {'error': str(e)}, 500)

@user_history_bp.route('/prediction/<prediction_id>', methods=['GET'])
@jwt_required()
def get_prediction_detail(prediction_id):
    """
    Get detailed information about a specific prediction
    Only accessible to the user who created the prediction
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        # Get the specific prediction
        prediction = db.db.prediction_history.find_one({
            '_id': ObjectId(prediction_id),
            'user_id': user_id  # Ensure user can only access their own predictions
        })
        
        if not prediction:
            return error_response("Prediction not found or access denied", {}, 404)
        
        # Format detailed response
        detailed_prediction = {
            'prediction_id': str(prediction['_id']),
            'product_analysis': {
                'product_name': prediction.get('product_info', {}).get('name', 'Unknown Product'),
                'product_category': prediction.get('product_info', {}).get('category', 'General'),
                'confidence_score': prediction.get('product_info', {}).get('confidence', 0),
                'identified_tags': prediction.get('product_info', {}).get('top_tags', []),
                'ai_analysis_source': prediction.get('product_info', {}).get('ai_analysis_source', 'Imagga AI')
            },
            'market_analysis': {
                'total_products_found': prediction.get('market_data', {}).get('total_products_found', 0),
                'average_price': prediction.get('market_data', {}).get('average_price', 0),
                'price_range': prediction.get('market_data', {}).get('price_range', [0, 0]),
                'sources_analyzed': prediction.get('market_data', {}).get('sources', []),
                'scraping_time': prediction.get('market_data', {}).get('scraping_time', '')
            },
            'price_recommendation': {
                'recommended_price': prediction.get('price_recommendation', {}).get('recommended_price', 0),
                'your_costs': {
                    'cost_price': prediction.get('user_costs', {}).get('cost_price', 0),
                    'shipping_fee': prediction.get('user_costs', {}).get('shipping_fee', 0),
                    'delivery_charge': prediction.get('user_costs', {}).get('delivery_charge', 0),
                    'total': prediction.get('user_costs', {}).get('total', 0)
                },
                'potential_profit': prediction.get('price_recommendation', {}).get('potential_profit', 0),
                'profit_percentage': prediction.get('price_recommendation', {}).get('profit_percentage', 0),
                'confidence_level': prediction.get('price_recommendation', {}).get('confidence', 'Low')
            },
            'competitive_analysis': {
                'cheaper_than_yours': prediction.get('price_recommendation', {}).get('cheaper_competitors', 0),
                'more_expensive_than_yours': prediction.get('price_recommendation', {}).get('expensive_competitors', 0),
                'your_competitiveness': prediction.get('price_recommendation', {}).get('competitiveness', 'Unknown')
            },
            'top_competitors': prediction.get('market_data', {}).get('products', [])[:8],
            'analysis_metadata': {
                'created_at': prediction.get('created_at'),
                'image_analyzed': bool(prediction.get('image_path')),
                'analysis_duration': 'Real-time'
            }
        }
        
        return success_response(
            "Prediction details retrieved successfully",
            serialize_document(detailed_prediction)
        )
        
    except Exception as e:
        return error_response("Failed to get prediction details", {'error': str(e)}, 500)

@user_history_bp.route('/prediction-stats', methods=['GET'])
@jwt_required()
def get_prediction_stats():
    """
    Get user's prediction statistics and insights
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        # Total predictions count
        total_predictions = db.db.prediction_history.count_documents({'user_id': user_id})
        
        if total_predictions == 0:
            return success_response("No predictions found", {
                'total_predictions': 0,
                'message': 'You haven\'t made any predictions yet. Start by uploading an image!'
            })
        
        # Today's predictions
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_predictions = db.db.prediction_history.count_documents({
            'user_id': user_id,
            'created_at': {'$gte': today_start}
        })
        
        # This week's predictions
        week_start = datetime.utcnow() - timedelta(days=7)
        week_predictions = db.db.prediction_history.count_documents({
            'user_id': user_id,
            'created_at': {'$gte': week_start}
        })
        
        # Most analyzed product categories - SAFELY handle None values
        category_pipeline = [
            {'$match': {'user_id': user_id, 'product_info.category': {'$ne': None}}},
            {'$group': {
                '_id': '$product_info.category',
                'count': {'$sum': 1},
                'avg_confidence': {'$avg': '$product_info.confidence'}
            }},
            {'$sort': {'count': -1}},
            {'$limit': 5}
        ]
        top_categories = list(db.db.prediction_history.aggregate(category_pipeline))
        
        # Average profit analysis - SAFELY handle None values
        profit_pipeline = [
            {'$match': {
                'user_id': user_id, 
                'price_recommendation.profit_percentage': {'$ne': None, '$exists': True},
                'price_recommendation.recommended_price': {'$ne': None, '$exists': True},
                'price_recommendation.potential_profit': {'$ne': None, '$exists': True}
            }},
            {'$group': {
                '_id': None,
                'avg_profit_percentage': {'$avg': '$price_recommendation.profit_percentage'},
                'avg_recommended_price': {'$avg': '$price_recommendation.recommended_price'},
                'total_potential_profit': {'$sum': '$price_recommendation.potential_profit'}
            }}
        ]
        profit_stats = list(db.db.prediction_history.aggregate(profit_pipeline))
        profit_stats = profit_stats[0] if profit_stats else {}
        
        # Recent activity timeline (last 7 days)
        activity_pipeline = [
            {'$match': {
                'user_id': user_id,
                'created_at': {'$gte': week_start}
            }},
            {'$group': {
                '_id': {
                    '$dateToString': {
                        'format': '%Y-%m-%d',
                        'date': '$created_at'
                    }
                },
                'daily_predictions': {'$sum': 1}
            }},
            {'$sort': {'_id': 1}}
        ]
        activity_timeline = list(db.db.prediction_history.aggregate(activity_pipeline))
        
        # Safe rounding function for stats
        def safe_round(value, decimals=2):
            if value is None:
                return 0.0
            try:
                return round(float(value), decimals)
            except (TypeError, ValueError):
                return 0.0
        
        stats = {
            'overview': {
                'total_predictions': total_predictions,
                'today_predictions': today_predictions,
                'week_predictions': week_predictions,
                'first_prediction_date': get_first_prediction_date(user_id)
            },
            'profit_analysis': {
                'average_profit_percentage': safe_round(profit_stats.get('avg_profit_percentage')),
                'average_recommended_price': safe_round(profit_stats.get('avg_recommended_price')),
                'total_potential_profit': safe_round(profit_stats.get('total_potential_profit'))
            },
            'product_insights': {
                'top_categories': serialize_document([{
                    'category': item['_id'],
                    'prediction_count': item['count'],
                    'average_confidence': safe_round(item.get('avg_confidence'))
                } for item in top_categories]),
                'most_analyzed_product': get_most_analyzed_product(user_id)
            },
            'activity_timeline': serialize_document([{
                'date': item['_id'],
                'predictions': item['daily_predictions']
            } for item in activity_timeline])
        }
        
        return success_response("Your prediction statistics retrieved successfully", stats)
        
    except Exception as e:
        return error_response("Failed to get prediction statistics", {'error': str(e)}, 500)
    
    
# Favourites Management Routes
@user_history_bp.route('/favourites', methods=['GET'])
@jwt_required()
def get_favourite_predictions():
    """
    Get user's favourite predictions
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        # Pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        skip = (page - 1) * per_page
        
        # Get user's favourite predictions
        favourites = list(db.db.user_favourites.find({'user_id': user_id})
                         .sort('added_at', -1)
                         .skip(skip)
                         .limit(per_page))
        
        # Get detailed prediction data for each favourite
        favourite_predictions = []
        for fav in favourites:
            prediction = db.db.prediction_history.find_one({
                '_id': ObjectId(fav['prediction_id']),
                'user_id': user_id  # Ensure user can only access their own predictions
            })
            
            if prediction:
                formatted_prediction = {
                    'favourite_id': str(fav['_id']),
                    'prediction_id': str(prediction['_id']),
                    'product_name': prediction.get('product_info', {}).get('name', 'Unknown Product'),
                    'product_category': prediction.get('product_info', {}).get('category', 'General'),
                    'confidence_score': prediction.get('product_info', {}).get('confidence', 0),
                    'market_analysis': {
                        'total_products_found': prediction.get('market_data', {}).get('total_products_found', 0),
                        'average_price': prediction.get('market_data', {}).get('average_price', 0),
                        'price_range': prediction.get('market_data', {}).get('price_range', [0, 0])
                    },
                    'price_recommendation': {
                        'recommended_price': prediction.get('price_recommendation', {}).get('recommended_price', 0),
                        'potential_profit': prediction.get('price_recommendation', {}).get('potential_profit', 0),
                        'profit_percentage': prediction.get('price_recommendation', {}).get('profit_percentage', 0)
                    },
                    'created_at': prediction.get('created_at'),
                    'added_to_favourites_at': fav.get('added_at'),
                    'notes': fav.get('notes', '')
                }
                favourite_predictions.append(formatted_prediction)
        
        # Total count for pagination
        total_count = db.db.user_favourites.count_documents({'user_id': user_id})
        
        pagination_data = {
            'page': page,
            'per_page': per_page,
            'total': total_count,
            'pages': (total_count + per_page - 1) // per_page
        }
        
        return success_response(
            "Your favourite predictions retrieved successfully",
            {
                'favourites': serialize_document(favourite_predictions),
                'pagination': pagination_data,
                'summary': {
                    'total_favourites': total_count,
                    'recently_added': favourite_predictions[0]['added_to_favourites_at'] if favourite_predictions else None
                }
            }
        )
        
    except Exception as e:
        return error_response("Failed to get favourite predictions", {'error': str(e)}, 500)

@user_history_bp.route('/favourites/check/<prediction_id>', methods=['GET'])
@jwt_required()
def check_favourite_status(prediction_id):
    """
    Check if a prediction is in user's favourites
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        # Check if in favourites
        favourite = db.db.user_favourites.find_one({
            'user_id': user_id,
            'prediction_id': prediction_id
        })
        
        is_favourite = favourite is not None
        
        response_data = {
            'prediction_id': prediction_id,
            'is_favourite': is_favourite
        }
        
        if is_favourite:
            response_data.update({
                'favourite_id': str(favourite['_id']),
                'added_at': favourite.get('added_at'),
                'notes': favourite.get('notes', '')
            })
        
        return success_response(
            "Favourite status checked successfully",
            response_data
        )
        
    except Exception as e:
        return error_response("Failed to check favourite status", {'error': str(e)}, 500)

@user_history_bp.route('/favourites/<prediction_id>', methods=['DELETE'])
@jwt_required()
def remove_from_favourites(prediction_id):
    """
    Remove a prediction from user's favourites
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        # Remove from favourites
        result = db.db.user_favourites.delete_one({
            'user_id': user_id,
            'prediction_id': prediction_id
        })
        
        if result.deleted_count == 0:
            return error_response("Prediction not found in your favourites", {}, 404)
        
        return success_response("Prediction removed from favourites successfully", {})
        
    except Exception as e:
        return error_response("Failed to remove prediction from favourites", {'error': str(e)}, 500)

@user_history_bp.route('/favourites/<favourite_id>/notes', methods=['PUT'])
@jwt_required()
def update_favourite_notes(favourite_id):
    """
    Update notes for a favourite prediction
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        data = request.get_json() or {}
        notes = data.get('notes', '')
        
        if not notes:
            return error_response("Notes cannot be empty", {}, 400)
        
        # Update notes
        result = db.db.user_favourites.update_one(
            {
                '_id': ObjectId(favourite_id),
                'user_id': user_id
            },
            {
                '$set': {
                    'notes': notes,
                    'updated_at': datetime.utcnow()
                }
            }
        )
        
        if result.matched_count == 0:
            return error_response("Favourite not found or access denied", {}, 404)
        
        return success_response("Notes updated successfully", {
            'favourite_id': favourite_id,
            'notes': notes
        })
        
    except Exception as e:
        return error_response("Failed to update notes", {'error': str(e)}, 500)

@user_history_bp.route('/favourites/<prediction_id>', methods=['POST'])
@jwt_required()
def add_to_favourites(prediction_id):
    """
    Add a prediction to user's favourites
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        # Check if prediction exists and belongs to user
        prediction = db.db.prediction_history.find_one({
            '_id': ObjectId(prediction_id),
            'user_id': user_id
        })
        
        if not prediction:
            return error_response("Prediction not found or access denied", {}, 404)
        
        # Check if already in favourites
        existing_favourite = db.db.user_favourites.find_one({
            'user_id': user_id,
            'prediction_id': prediction_id
        })
        
        if existing_favourite:
            return error_response("This prediction is already in your favourites", {}, 400)
        
        # Get notes from request (optional) - Handle both JSON and form data
        notes = ''
        if request.is_json:
            data = request.get_json() or {}
            notes = data.get('notes', '')
        else:
            notes = request.form.get('notes', '')
        
        # Add to favourites
        favourite_data = {
            'user_id': user_id,
            'prediction_id': prediction_id,
            'notes': notes,
            'added_at': datetime.utcnow()
        }
        
        result = db.db.user_favourites.insert_one(favourite_data)
        
        return success_response(
            "Prediction added to favourites successfully",
            {
                'favourite_id': str(result.inserted_id),
                'prediction_id': prediction_id,
                'product_name': prediction.get('product_info', {}).get('name', 'Unknown Product'),
                'added_at': favourite_data['added_at'],
                'notes': notes
            }
        )
        
    except Exception as e:
        return error_response("Failed to add prediction to favourites", {'error': str(e)}, 500)
    
@user_history_bp.route('/delete-prediction/<prediction_id>', methods=['DELETE'])
@jwt_required()
def delete_prediction(prediction_id):
    """
    Delete a specific prediction (user can only delete their own predictions)
    """
    try:
        user_id = get_jwt_identity()
        
        # Check if user is allowed (Not ADMIN)
        if not check_user_role(user_id):
            return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
        
        # Delete the prediction (only if it belongs to the user)
        result = db.db.prediction_history.delete_one({
            '_id': ObjectId(prediction_id),
            'user_id': user_id
        })
        
        if result.deleted_count == 0:
            return error_response("Prediction not found or access denied", {}, 404)
        
        return success_response("Prediction deleted successfully", {})
        
    except Exception as e:
        return error_response("Failed to delete prediction", {'error': str(e)}, 500)

# Helper functions
def check_user_role(user_id):
    """Check if user is not ADMIN"""
    try:
        user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})
        if user_doc and user_doc.get('role') == 'ADMIN':
            return False  # Admin not allowed
        return True  # Seller/User allowed
    except:
        return True  # Default allow if error

def get_first_prediction_date(user_id):
    """Get the date of user's first prediction"""
    try:
        first_prediction = db.db.prediction_history.find_one(
            {'user_id': user_id},
            sort=[('created_at', 1)]
        )
        return first_prediction.get('created_at') if first_prediction else None
    except:
        return None

def get_most_analyzed_product(user_id):
    """Get the most frequently analyzed product"""
    try:
        pipeline = [
            {'$match': {'user_id': user_id}},
            {'$group': {
                '_id': '$product_info.name',
                'count': {'$sum': 1},
                'avg_price': {'$avg': '$price_recommendation.recommended_price'}
            }},
            {'$sort': {'count': -1}},
            {'$limit': 1}
        ]
        result = list(db.db.prediction_history.aggregate(pipeline))
        if result:
            return {
                'product_name': result[0]['_id'],
                'analysis_count': result[0]['count'],
                'average_price': round(result[0].get('avg_price', 0), 2)
            }
        return None
    except:
        return None