"""
Flask API for Price Prediction Model
"""

from flask import Flask, request, jsonify
from model import PricePredictionModel
import logging
from datetime import datetime

app = Flask(__name__)
model = PricePredictionModel(model_path='price_model.joblib')

# Load model at startup
try:
    model.load()
    app.logger.info("ML Model loaded successfully!")
except Exception as e:
    app.logger.error(f"Failed to load model: {str(e)}")
    model = None

@app.route('/')
def home():
    """Home endpoint"""
    return jsonify({
        'message': 'Price Prediction ML Model API',
        'status': 'running',
        'endpoints': {
            '/predict': 'POST - Make price prediction',
            '/health': 'GET - API health check',
            '/model-info': 'GET - Model information'
        }
    })

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy' if model is not None else 'unhealthy',
        'timestamp': datetime.now().isoformat(),
        'model_loaded': model is not None
    })

@app.route('/model-info', methods=['GET'])
def model_info():
    """Get model information"""
    if model is None:
        return jsonify({'error': 'Model not loaded'}), 500
    
    try:
        feature_importance = model.get_feature_importance()
        
        return jsonify({
            'model_name': 'RandomForestRegressor',
            'features': model.feature_columns,
            'feature_importance': feature_importance,
            'model_loaded': True,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/predict', methods=['POST'])
def predict():
    """Make price prediction"""
    if model is None:
        return jsonify({'error': 'Model not loaded. Please train the model first.'}), 500
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No input data provided'}), 400
        
        # Validate required fields
        required_fields = [
            'product_category',
            'market_avg_price', 
            'competitor_count',
            'product_condition',
            'seller_rating',
            'shipping_cost',
            'seasonality'
        ]
        
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return jsonify({
                'error': f'Missing required fields: {missing_fields}',
                'required_fields': required_fields
            }), 400
        
        # Make prediction
        prediction = model.predict(data)
        
        return jsonify({
            'success': True,
            'prediction': prediction,
            'input_data': data,
            'timestamp': datetime.now().isoformat()
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        app.logger.error(f"Prediction error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/predict/batch', methods=['POST'])
def predict_batch():
    """Make batch predictions"""
    if model is None:
        return jsonify({'error': 'Model not loaded'}), 500
    
    try:
        data = request.get_json()
        
        if not data or not isinstance(data, list):
            return jsonify({'error': 'Input must be a list of objects'}), 400
        
        predictions = []
        for item in data:
            try:
                prediction = model.predict(item)
                predictions.append({
                    'input': item,
                    'prediction': prediction
                })
            except Exception as e:
                predictions.append({
                    'input': item,
                    'error': str(e),
                    'prediction': None
                })
        
        return jsonify({
            'success': True,
            'predictions': predictions,
            'total': len(predictions),
            'successful': len([p for p in predictions if p.get('prediction')]),
            'failed': len([p for p in predictions if p.get('error')]),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        app.logger.error(f"Batch prediction error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)