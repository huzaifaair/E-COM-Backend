"""
Training script for Price Prediction Model
"""

import pandas as pd
import numpy as np
from model import PricePredictionModel
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_sample_data(num_samples=1000):
    """Generate sample training data"""
    logger.info(f"Generating {num_samples} sample data points...")
    
    # Product categories
    categories = ['Electronics', 'Fashion', 'Home & Kitchen', 'Sports', 'Books', 'Beauty']
    
    # Product conditions
    conditions = ['New', 'Used - Like New', 'Refurbished', 'Used - Good']
    
    data = []
    for i in range(num_samples):
        category = np.random.choice(categories)
        condition = np.random.choice(conditions)
        
        # Base price based on category
        base_prices = {
            'Electronics': 500,
            'Fashion': 80,
            'Home & Kitchen': 150,
            'Sports': 200,
            'Books': 25,
            'Beauty': 50
        }
        
        base_price = base_prices[category]
        
        # Generate features
        market_avg_price = base_price * np.random.uniform(0.7, 1.3)
        competitor_count = np.random.randint(5, 50)
        seller_rating = np.random.uniform(3.0, 5.0)
        shipping_cost = np.random.uniform(5, 50)
        seasonality = np.random.uniform(0.8, 1.2)  # Seasonal factor
        
        # Calculate optimal price (target)
        condition_factor = {
            'New': 1.0,
            'Used - Like New': 0.8,
            'Refurbished': 0.7,
            'Used - Good': 0.6
        }
        
        # Business logic for optimal price
        optimal_price = market_avg_price * condition_factor[condition]
        optimal_price *= (1 + (seller_rating - 3) * 0.1)  # Higher rating = higher price
        optimal_price *= seasonality
        optimal_price = max(optimal_price, base_price * 0.5)  # Minimum price
        
        # Add some noise
        optimal_price *= np.random.uniform(0.95, 1.05)
        
        data.append({
            'product_id': f'PROD_{i:04d}',
            'product_category': category,
            'market_avg_price': round(market_avg_price, 2),
            'competitor_count': competitor_count,
            'product_condition': condition,
            'seller_rating': round(seller_rating, 1),
            'shipping_cost': round(shipping_cost, 2),
            'seasonality': round(seasonality, 2),
            'optimal_price': round(optimal_price, 2)
        })
    
    df = pd.DataFrame(data)
    
    # Save sample data
    os.makedirs('data', exist_ok=True)
    df.to_csv('data/sample_data.csv', index=False)
    logger.info(f"Sample data saved to data/sample_data.csv")
    
    return df

def main():
    """Main training function"""
    logger.info("Starting Price Prediction Model Training")
    
    # Check if sample data exists, else generate
    if os.path.exists('data/sample_data.csv'):
        logger.info("Loading existing sample data...")
        data = pd.read_csv('data/sample_data.csv')
    else:
        logger.info("Generating new sample data...")
        data = generate_sample_data(1000)
    
    # Initialize model
    model = PricePredictionModel(model_path='price_model.joblib')
    
    # Train model
    metrics = model.train(data, target_column='optimal_price')
    
    # Save model
    model.save()
    
    # Print metrics
    logger.info("\n" + "="*50)
    logger.info("TRAINING RESULTS")
    logger.info("="*50)
    logger.info(f"Training R² Score: {metrics['train_score']:.4f}")
    logger.info(f"Testing R² Score:  {metrics['test_score']:.4f}")
    logger.info(f"MAE: ${metrics['mae']:.2f}")
    logger.info(f"RMSE: ${metrics['rmse']:.2f}")
    
    # Feature importance
    logger.info("\nFeature Importance:")
    for feature, importance in metrics['feature_importance'].items():
        logger.info(f"  {feature}: {importance:.4f}")
    
    # Test prediction
    test_input = {
        'product_category': 'Electronics',
        'market_avg_price': 299.99,
        'competitor_count': 15,
        'product_condition': 'New',
        'seller_rating': 4.5,
        'shipping_cost': 15.99,
        'seasonality': 1.1
    }
    
    prediction = model.predict(test_input)
    logger.info("\n" + "="*50)
    logger.info("TEST PREDICTION")
    logger.info("="*50)
    logger.info(f"Input: {test_input}")
    logger.info(f"Predicted Price: ${prediction['predicted_price']:.2f}")
    logger.info(f"Confidence: {prediction['confidence']:.2%}")
    
    logger.info("\nTraining completed successfully!")

if __name__ == "__main__":
    main()