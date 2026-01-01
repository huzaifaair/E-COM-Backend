"""
Prediction script for Price Prediction Model
"""

import pandas as pd
import json
import sys
from model import PricePredictionModel
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def predict_from_input():
    """Make prediction from command line input"""
    model = PricePredictionModel(model_path='price_model.joblib')
    
    try:
        model.load()
        logger.info("Model loaded successfully!")
    except FileNotFoundError:
        logger.error("Model not found. Please run train.py first.")
        return
    
    # Get input from user
    print("\n" + "="*50)
    print("PRICE PREDICTION INPUT")
    print("="*50)
    
    input_data = {}
    
    input_data['product_category'] = input("Product Category (Electronics/Fashion/Home & Kitchen/Sports/Books/Beauty): ")
    input_data['market_avg_price'] = float(input("Market Average Price ($): "))
    input_data['competitor_count'] = int(input("Number of Competitors: "))
    input_data['product_condition'] = input("Product Condition (New/Used - Like New/Refurbished/Used - Good): ")
    input_data['seller_rating'] = float(input("Seller Rating (1-5): "))
    input_data['shipping_cost'] = float(input("Shipping Cost ($): "))
    input_data['seasonality'] = float(input("Seasonality Factor (0.8-1.2): "))
    
    try:
        result = model.predict(input_data)
        
        print("\n" + "="*50)
        print("PREDICTION RESULT")
        print("="*50)
        print(f"Predicted Optimal Price: ${result['predicted_price']:.2f}")
        print(f"Prediction Confidence: {result['confidence']:.2%}")
        print(f"Model Used: {result['model_name']}")
        
        # Feature importance
        importance = model.get_feature_importance()
        print("\nFeature Importance:")
        for feature, imp in sorted(importance.items(), key=lambda x: x[1], reverse=True):
            print(f"  {feature}: {imp:.4f}")
            
    except Exception as e:
        logger.error(f"Prediction failed: {str(e)}")

def predict_batch(file_path):
    """Make batch predictions from CSV file"""
    model = PricePredictionModel(model_path='price_model.joblib')
    
    try:
        model.load()
        logger.info("Model loaded successfully!")
    except FileNotFoundError:
        logger.error("Model not found. Please run train.py first.")
        return
    
    try:
        data = pd.read_csv(file_path)
        logger.info(f"Loaded {len(data)} records from {file_path}")
        
        predictions = []
        for idx, row in data.iterrows():
            try:
                prediction = model.predict(row.to_dict())
                predictions.append({
                    **row.to_dict(),
                    'predicted_price': prediction['predicted_price'],
                    'confidence': prediction['confidence']
                })
            except Exception as e:
                logger.warning(f"Failed to predict row {idx}: {str(e)}")
                predictions.append({
                    **row.to_dict(),
                    'predicted_price': None,
                    'confidence': None,
                    'error': str(e)
                })
        
        # Save results
        output_file = f"predictions_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv"
        pd.DataFrame(predictions).to_csv(output_file, index=False)
        logger.info(f"Predictions saved to {output_file}")
        
    except Exception as e:
        logger.error(f"Batch prediction failed: {str(e)}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == 'batch':
        if len(sys.argv) > 2:
            predict_batch(sys.argv[2])
        else:
            logger.error("Please provide CSV file path for batch prediction")
    else:
        predict_from_input()