"""
Price Prediction ML Model
Uses Random Forest for price prediction with feature engineering
"""

import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import logging
from datetime import datetime
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PricePredictionModel:
    """
    ML Model for Price Prediction
    
    Features:
    - product_category (categorical)
    - market_avg_price (numerical)
    - competitor_count (numerical)
    - product_condition (categorical)
    - seller_rating (numerical)
    - shipping_cost (numerical)
    - seasonality (numerical)
    """
    
    def __init__(self, model_path='price_model.joblib'):
        self.model_path = model_path
        self.model = None
        self.label_encoders = {}
        self.scaler = StandardScaler()
        self.feature_columns = [
            'product_category_encoded',
            'market_avg_price',
            'competitor_count', 
            'product_condition_encoded',
            'seller_rating',
            'shipping_cost',
            'seasonality'
        ]
        
    def prepare_features(self, data):
        """Prepare features for training/prediction"""
        df = data.copy()
        
        # Encode categorical features
        if 'product_category' in df.columns:
            if 'product_category' not in self.label_encoders:
                self.label_encoders['product_category'] = LabelEncoder()
                self.label_encoders['product_category'].fit(df['product_category'])
            df['product_category_encoded'] = self.label_encoders['product_category'].transform(df['product_category'])
        
        if 'product_condition' in df.columns:
            if 'product_condition' not in self.label_encoders:
                self.label_encoders['product_condition'] = LabelEncoder()
                self.label_encoders['product_condition'].fit(df['product_condition'])
            df['product_condition_encoded'] = self.label_encoders['product_condition'].transform(df['product_condition'])
        
        # Ensure all required columns exist
        for col in self.feature_columns:
            if col not in df.columns:
                df[col] = 0
        
        return df[self.feature_columns]
    
    def train(self, data, target_column='optimal_price', test_size=0.2, random_state=42):
        """
        Train the ML model
        
        Parameters:
        - data: DataFrame with features and target
        - target_column: Column to predict
        - test_size: Test set size (0.2 = 20%)
        - random_state: Random seed for reproducibility
        """
        logger.info("Starting model training...")
        
        # Prepare features
        X = self.prepare_features(data)
        y = data[target_column]
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train model
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=random_state,
            n_jobs=-1
        )
        
        self.model.fit(X_train_scaled, y_train)
        logger.info("Model training completed!")
        
        # Evaluate
        train_score = self.model.score(X_train_scaled, y_train)
        test_score = self.model.score(X_test_scaled, y_test)
        
        # Make predictions
        y_pred = self.model.predict(X_test_scaled)
        
        # Calculate metrics
        mae = mean_absolute_error(y_test, y_pred)
        mse = mean_squared_error(y_test, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_test, y_pred)
        
        metrics = {
            'train_score': train_score,
            'test_score': test_score,
            'mae': mae,
            'mse': mse,
            'rmse': rmse,
            'r2': r2,
            'feature_importance': dict(zip(self.feature_columns, self.model.feature_importances_))
        }
        
        logger.info(f"Training Metrics: R² = {r2:.4f}, RMSE = {rmse:.2f}, MAE = {mae:.2f}")
        
        return metrics
    
    def predict(self, input_data):
        """
        Make price prediction
        
        Parameters:
        - input_data: Dictionary or DataFrame with features
        
        Returns:
        - predicted_price: Predicted optimal price
        - confidence: Prediction confidence (0-1)
        """
        if self.model is None:
            raise ValueError("Model not trained. Please train or load a model first.")
        
        # Convert input to DataFrame if it's a dictionary
        if isinstance(input_data, dict):
            input_df = pd.DataFrame([input_data])
        else:
            input_df = input_data.copy()
        
        # Prepare features
        X = self.prepare_features(input_df)
        X_scaled = self.scaler.transform(X)
        
        # Make prediction
        prediction = self.model.predict(X_scaled)[0]
        
        # Calculate confidence (based on feature importance and variance)
        confidences = []
        for tree in self.model.estimators_:
            tree_pred = tree.predict(X_scaled)[0]
            confidences.append(abs(tree_pred - prediction) / (prediction + 1e-10))
        
        # Confidence is inverse of variance
        confidence = max(0, 1 - np.mean(confidences))
        confidence = min(1, confidence)  # Cap at 1
        
        return {
            'predicted_price': float(prediction),
            'confidence': float(confidence),
            'model_name': 'RandomForestRegressor',
            'timestamp': datetime.now().isoformat()
        }
    
    def save(self, path=None):
        """Save model to disk"""
        save_path = path or self.model_path
        model_data = {
            'model': self.model,
            'label_encoders': self.label_encoders,
            'scaler': self.scaler,
            'feature_columns': self.feature_columns
        }
        joblib.dump(model_data, save_path)
        logger.info(f"Model saved to {save_path}")
    
    def load(self, path=None):
        """Load model from disk"""
        load_path = path or self.model_path
        if not os.path.exists(load_path):
            raise FileNotFoundError(f"Model file not found: {load_path}")
        
        model_data = joblib.load(load_path)
        self.model = model_data['model']
        self.label_encoders = model_data['label_encoders']
        self.scaler = model_data['scaler']
        self.feature_columns = model_data['feature_columns']
        logger.info(f"Model loaded from {load_path}")
        return self
    
    def get_feature_importance(self):
        """Get feature importance scores"""
        if self.model is None:
            raise ValueError("Model not trained")
        
        return dict(zip(self.feature_columns, self.model.feature_importances_))