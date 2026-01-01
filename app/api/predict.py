from flask import Blueprint, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
import os
import tempfile
import requests
import random
import re
from datetime import datetime
from app.extensions import db
from app.schemas.marshmallow_schemas import ProductPredictSchema
from app.utils.responses import success_response, error_response
from app.utils.helpers import allowed_file
from bson.objectid import ObjectId

predict_bp = Blueprint('predict', __name__, url_prefix='/api/predict')

# APIs Configuration from Environment
IMAGGA_API_KEY = os.getenv('IMAGGA_API_KEY', 'acc_6196ea28a2a74ac')
IMAGGA_API_SECRET = os.getenv('IMAGGA_API_SECRET', '70f9a331fb3d1f41a75d8cd10edfe7e0')
IMAGGA_BASE_URL = os.getenv('IMAGGA_BASE_URL', 'https://api.imagga.com/v2')

# RapidAPI Keys - ONLY AMAZON
RAPIDAPI_KEY = os.getenv('RAPIDAPI_KEY', '')
RAPIDAPI_HOST_AMAZON = os.getenv('RAPIDAPI_HOST_AMAZON', 'real-time-amazon-data.p.rapidapi.com')

# API Status Tracking - ONLY AMAZON
API_STATUS = {
    'amazon': True
}

def check_user_role(user_id):
    """Check if user is ADMIN and block access"""
    try:
        user_doc = db.db.users.find_one({'_id': ObjectId(user_id)})
        if user_doc and user_doc.get('role') == 'ADMIN':
            return False  # Admin not allowed
        return True  # Seller/User allowed
    except:
        return True  # Default allow if error

@predict_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_and_predict():
    """
    Main Prediction Endpoint with Imagga AI + Real Web Scraping
    ONLY for SELLER and USER roles - ADMIN not allowed
    """
    current_app.logger.info("🚀 Starting prediction request...")
    
    # 🔹 Step 0: Check if user is allowed (Not ADMIN)
    user_id = get_jwt_identity()
    if not check_user_role(user_id):
        return error_response("Access denied. This feature is not available for ADMIN accounts.", {}, 403)
    
    if 'file' not in request.files:
        return error_response("No image provided", {}, 400)

    image_file = request.files['file']
    if image_file.filename == '' or not allowed_file(image_file.filename):
        return error_response("Invalid image file. Supported formats: JPG, JPEG, PNG", {}, 400)

    # Validate additional fields
    schema = ProductPredictSchema()
    data = request.form.to_dict()
    errors = schema.validate(data)
    if errors:
        return error_response("Validation error", errors, 400)
    
    # Save image temporarily
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
    filepath = temp_file.name
    image_file.save(filepath)

    try:
        # 🔹 Step 1: Imagga AI Image Analysis
        current_app.logger.info("🤖 Analyzing image with Imagga AI...")
        imagga_analysis = analyze_image_with_imagga(filepath)
        
        if not imagga_analysis.get('tags'):
            return error_response("Could not identify product from image. Please try a clearer image.", {}, 400)

        # 🔹 Step 2: Extract Product Information
        product_info = extract_product_info(imagga_analysis)
        current_app.logger.info(f"📦 Identified Product: {product_info['name']}")
        
        # 🔹 Step 3: Real Web Scraping from ONLY AMAZON
        current_app.logger.info("🌐 Scraping market prices from Amazon...")
        market_data = real_web_scraping(product_info['name'])
        
        if not market_data.get('products'):
            return error_response("No market data found for this product. Please try a different image.", {}, 404)

        # 🔹 Step 4: Calculate User Costs
        user_costs = calculate_user_costs(data)
        
        # 🔹 Step 5: Price Prediction & Profit Calculation
        price_recommendation = calculate_price_recommendation(market_data, user_costs)
        
        # 🔹 Step 6: Save to Database
        prediction_data = {
            'user_id': user_id,
            'image_path': filepath,
            'product_info': product_info,
            'market_data': market_data,
            'user_costs': user_costs,
            'price_recommendation': price_recommendation,
            'created_at': datetime.utcnow(),
            'apis_used': list(API_STATUS.keys()),
            'apis_status': API_STATUS.copy()
        }
        
        db.db.prediction_history.insert_one(prediction_data)

        # 🔹 Step 7: Prepare Response
        response_data = {
            "product_analysis": {
                "product_name": product_info['name'],
                "product_category": product_info['category'],
                "confidence_score": product_info['confidence'],
                "identified_tags": product_info['top_tags'][:5],
                "ai_analysis_source": "Imagga AI"
            },
            "market_analysis": {
                "total_products_found": len(market_data['products']),
                "price_range": market_data['price_range'],
                "average_price": market_data['average_price'],
                "marketplaces_analyzed": market_data['sources'],
                "apis_status": API_STATUS,
                "scraping_time": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            },
            "price_recommendation": {
                "recommended_price": price_recommendation['recommended_price'],
                "your_total_cost": user_costs['total'],
                "potential_profit": price_recommendation['potential_profit'],
                "profit_percentage": price_recommendation['profit_percentage'],
                "confidence_level": price_recommendation['confidence']
            },
            "competitive_analysis": {
                "cheaper_than_yours": price_recommendation['cheaper_competitors'],
                "more_expensive_than_yours": price_recommendation['expensive_competitors'],
                "your_competitiveness": price_recommendation['competitiveness']
            },
            "top_competitors": market_data['products'][:6]  # Show top 6 competitors
        }

        return success_response("✅ Price prediction completed successfully", response_data)

    except Exception as e:
        current_app.logger.error(f"❌ Prediction failed: {str(e)}")
        return error_response("Prediction service temporarily unavailable", {"error": str(e)}, 500)
        
    finally:
        # Clean up temporary file
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
        except:
            pass

def analyze_image_with_imagga(image_path):
    """Analyze image using Imagga API to detect product tags"""
    try:
        with open(image_path, 'rb') as image_file:
            image_data = image_file.read()
        
        # Send to Imagga Tags API
        response = requests.post(
            f'{IMAGGA_BASE_URL}/tags',
            files={'image': image_data},
            auth=(IMAGGA_API_KEY, IMAGGA_API_SECRET),
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json().get('result', {})
        else:
            current_app.logger.error(f"Imagga API Error: {response.status_code} - {response.text}")
            return {'tags': []}
            
    except Exception as e:
        current_app.logger.error(f"Imagga analysis failed: {str(e)}")
        return {'tags': []}

def extract_product_info(imagga_analysis):
    """Extract product name and category from Imagga tags"""
    tags = imagga_analysis.get('tags', [])
    
    if not tags:
        return {
            'name': 'General Product',
            'category': 'General',
            'confidence': 0,
            'top_tags': []
        }
    
    # Get top tags with confidence > 20%
    top_tags = [tag for tag in tags if tag.get('confidence', 0) > 20]
    
    # Extract product name from top tag
    product_name = top_tags[0]['tag']['en'] if top_tags else 'Product'
    
    # Determine category
    category = determine_product_category([tag['tag']['en'] for tag in top_tags])
    
    return {
        'name': product_name.title(),
        'category': category,
        'confidence': top_tags[0]['confidence'] if top_tags else 0,
        'top_tags': [tag['tag']['en'] for tag in top_tags[:10]]
    }

def determine_product_category(tags):
    """Determine product category from tags"""
    category_keywords = {
        'Electronics': ['phone', 'mobile', 'laptop', 'computer', 'tablet', 'camera', 'headphone', 
                       'earphone', 'smartphone', 'electronic', 'device', 'tech', 'watch', 'smartwatch',
                       'charger', 'battery', 'power', 'usb', 'wireless', 'bluetooth'],
        'Fashion': ['shirt', 'dress', 'shoe', 'jeans', 'jacket', 'fashion', 'clothing', 'wear',
                   'accessory', 'bag', 'watch', 'jewelry', 'sneaker', 'boot', 'hat', 'cap',
                   't-shirt', 'top', 'skirt', 'pant', 'short', 'underwear'],
        'Home & Kitchen': ['kitchen', 'home', 'furniture', 'appliance', 'cookware', 'utensil',
                          'decor', 'living', 'bedroom', 'sofa', 'chair', 'table', 'bed',
                          'mattress', 'pillow', 'blanket', 'curtain', 'carpet'],
        'Sports': ['sports', 'fitness', 'gym', 'outdoor', 'exercise', 'sport', 'ball', 'racket',
                  'bicycle', 'bike', 'yoga', 'running', 'football', 'cricket', 'tennis'],
        'Books': ['book', 'novel', 'magazine', 'publication', 'reading', 'textbook', 'comic'],
        'Beauty': ['beauty', 'cosmetic', 'skincare', 'makeup', 'perfume', 'cream', 'lotion',
                  'shampoo', 'conditioner', 'soap', 'brush', 'mirror'],
        'Automotive': ['car', 'bike', 'motorcycle', 'auto', 'vehicle', 'tire', 'engine', 'oil'],
        'Toys': ['toy', 'game', 'puzzle', 'doll', 'lego', 'play', 'kids', 'children']
    }
    
    tags_lower = [tag.lower() for tag in tags]
    
    for category, keywords in category_keywords.items():
        if any(keyword in ' '.join(tags_lower) for keyword in keywords):
            return category
    
    return 'General'

def real_web_scraping(product_name):
    """
    Real web scraping from ONLY AMAZON
    If Amazon API fails, use Amazon mock data
    """
    try:
        all_products = []
        
        # Reset API status
        global API_STATUS
        API_STATUS = {'amazon': True}
        
        # Scrape ONLY from Amazon
        amazon_products = scrape_amazon_api(product_name)
        
        # If Amazon API fails, use mock data as fallback
        if not amazon_products and API_STATUS['amazon']:
            current_app.logger.warning("Amazon API failed, using Amazon mock data")
            amazon_products = scrape_amazon_mock(product_name)
            API_STATUS['amazon'] = False
        
        # Combine all products (only Amazon)
        all_products.extend(amazon_products)
        
        # Remove duplicates and invalid entries
        all_products = [p for p in all_products if p['price'] > 0]
        all_products = remove_duplicate_products(all_products)
        
        # Calculate market statistics
        if all_products:
            prices = [p['price'] for p in all_products]
            price_range = [min(prices), max(prices)]
            average_price = sum(prices) / len(prices)
        else:
            # Fallback to mock data if all APIs fail
            current_app.logger.warning("Amazon API failed, using complete mock data")
            return generate_mock_market_data(product_name)
        
        return {
            'products': all_products[:25],  # Return top 25 products
            'price_range': [round(price_range[0], 2), round(price_range[1], 2)],
            'average_price': round(average_price, 2),
            'sources': list(set(p['source'] for p in all_products)),
            'total_products_found': len(all_products)
        }
        
    except Exception as e:
        current_app.logger.error(f"Real scraping error: {str(e)}")
        # Fallback to mock data if scraping fails
        return generate_mock_market_data(product_name)

# ============ PRICE CONVERSION HELPER ============

def safe_convert_price(price_value):
    """Safely convert price string to float"""
    if not price_value:
        return 0.0
    
    try:
        # Convert to string
        price_str = str(price_value)
        
        # Remove currency symbols and text
        price_str = price_str.replace('$', '').replace('€', '').replace('£', '').replace(',', '')
        price_str = price_str.replace('USD', '').replace('US', '').replace('INR', '').replace('PKR', '')
        
        # Handle price ranges like "$9.99 - $12.99"
        if '-' in price_str:
            parts = price_str.split('-')
            price_str = parts[0].strip()
        
        # Remove any remaining non-numeric except decimal point
        price_str = re.sub(r'[^\d.]', '', price_str)
        
        # Convert to float
        if price_str:
            result = float(price_str)
            return round(result, 2)
        else:
            return 0.0
    except (ValueError, TypeError) as e:
        current_app.logger.warning(f"Price conversion failed for '{price_value}': {str(e)}")
        return 0.0

# ============ REAL API SCRAPING FUNCTIONS ============

def scrape_amazon_api(product_name):
    """Scrape Amazon using RapidAPI - ONLY REAL API"""
    if not RAPIDAPI_KEY:
        return []
    
    try:
        url = "https://real-time-amazon-data.p.rapidapi.com/search"
        querystring = {
            "query": product_name,
            "page": "1",
            "country": "US",
            "sort_by": "RELEVANCE",
            "product_condition": "ALL"
        }
        
        headers = {
            "x-rapidapi-key": RAPIDAPI_KEY,
            "x-rapidapi-host": RAPIDAPI_HOST_AMAZON
        }
        
        response = requests.get(url, headers=headers, params=querystring, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            products = []
            
            if data.get('data', {}).get('products'):
                for item in data['data']['products'][:6]:  # Limit to 6 products
                    products.append({
                        'title': item.get('product_title', ''),
                        'price': safe_convert_price(item.get('product_price', 0)),
                        'source': 'Amazon',
                        'url': item.get('product_url', ''),
                        'rating': float(item.get('product_star_rating', 0)) if item.get('product_star_rating') else 0,
                        'reviews': int(item.get('product_num_ratings', 0)) if item.get('product_num_ratings') else 0,
                        'seller': item.get('product_seller', 'Amazon'),
                        'delivery': item.get('delivery_info', '')
                    })
                current_app.logger.info(f"✅ Amazon API successful: Found {len(products)} products")
                return products
            else:
                current_app.logger.warning("Amazon API: No products found in response")
                return []
        else:
            current_app.logger.error(f"Amazon API Error: {response.status_code}")
            return []
            
    except Exception as e:
        current_app.logger.error(f"Amazon API failed: {str(e)}")
        return []

# ============ MOCK DATA FUNCTIONS (FALLBACK) ============

def scrape_amazon_mock(product_name):
    """Mock Amazon data for fallback - REALISTIC PRICES"""
    mock_products = []
    
    # Get realistic base price based on product type
    base_price = generate_realistic_price(product_name)
    
    # Generate 6 mock products with realistic variations
    for i in range(6):
        price_variation = random.uniform(0.7, 1.3)  # 30% variation
        price = base_price * price_variation
        
        # Realistic product titles based on actual Amazon patterns
        titles = [
            f"{product_name} - Premium Edition #{i+1}",
            f"Best Selling {product_name} - Model {i+1}",
            f"Wireless {product_name} with Advanced Features",
            f"{product_name} Pro - Latest Version",
            f"Amazon's Choice: {product_name}",
            f"{product_name} - Customer Favorite"
        ]
        
        mock_products.append({
            'title': titles[i % len(titles)] + " (Mock Data)",
            'price': round(price, 2),
            'source': 'Amazon',
            'url': f'https://amazon.com/dp/amz{random.randint(100000, 999999)}',
            'rating': round(random.uniform(3.8, 4.8), 1),  # Realistic ratings
            'reviews': random.randint(100, 5000),  # Realistic review counts
            'seller': f'Amazon Seller {i+1}',
            'delivery': 'FREE Delivery' if random.random() > 0.4 else 'Prime Delivery'
        })
    
    current_app.logger.info(f"📊 Using Amazon Mock Data: Generated {len(mock_products)} products")
    return mock_products

def generate_realistic_price(product_name):
    """Generate realistic base price based on product type"""
    product_lower = product_name.lower()
    
    # REALISTIC PRICES based on actual market
    if 'mouse' in product_lower:
        return random.choice([15.99, 24.99, 29.99, 34.99, 49.99])  # Real mouse prices
    elif any(word in product_lower for word in ['phone', 'mobile', 'smartphone']):
        return random.choice([299.99, 399.99, 499.99, 699.99, 899.99])
    elif any(word in product_lower for word in ['laptop', 'notebook']):
        return random.choice([499.99, 699.99, 899.99, 1199.99, 1499.99])
    elif any(word in product_lower for word in ['headphone', 'earphone', 'earbud']):
        return random.choice([29.99, 49.99, 79.99, 129.99, 199.99])
    elif any(word in product_lower for word in ['watch', 'smartwatch']):
        return random.choice([99.99, 149.99, 199.99, 299.99, 399.99])
    elif any(word in product_lower for word in ['shirt', 'dress', 'clothing']):
        return random.choice([19.99, 24.99, 29.99, 39.99, 49.99])
    elif any(word in product_lower for word in ['shoe', 'sneaker']):
        return random.choice([49.99, 69.99, 89.99, 119.99, 149.99])
    elif any(word in product_lower for word in ['book']):
        return random.choice([9.99, 14.99, 19.99, 24.99, 29.99])
    elif 'camera' in product_lower:
        return random.choice([199.99, 299.99, 499.99, 799.99, 1199.99])
    elif any(word in product_lower for word in ['keyboard', 'computer']):
        return random.choice([29.99, 49.99, 79.99, 99.99, 129.99])
    else:
        # Default for general products
        return random.choice([24.99, 34.99, 49.99, 69.99, 89.99])

def generate_mock_market_data(product_name):
    """Generate complete mock market data when Amazon API fails"""
    base_price = generate_realistic_price(product_name)
    all_products = []
    
    # Generate 8-12 mock products for better statistics
    num_products = random.randint(8, 12)
    
    for i in range(num_products):
        price_variation = random.uniform(0.6, 1.4)
        price = base_price * price_variation
        
        # Realistic product variations
        conditions = ['New', 'Refurbished', 'Used - Like New', 'Open Box']
        sellers = ['Amazon Direct', 'Prime Seller', 'Top Rated Seller', 'Official Store']
        
        all_products.append({
            'title': f'{product_name} - {conditions[i % len(conditions)]} #{i+1} (Mock Data)',
            'price': round(price, 2),
            'source': 'Amazon',
            'url': f'https://amazon.com/dp/mock{random.randint(100000, 999999)}',
            'rating': round(random.uniform(3.5, 4.9), 1),
            'reviews': random.randint(50, 10000),
            'seller': sellers[i % len(sellers)]
        })
    
    # Calculate statistics
    prices = [p['price'] for p in all_products]
    price_range = [min(prices), max(prices)]
    average_price = sum(prices) / len(prices)
    
    return {
        'products': all_products,
        'price_range': [round(price_range[0], 2), round(price_range[1], 2)],
        'average_price': round(average_price, 2),
        'sources': ['Amazon'],
        'total_products_found': len(all_products)
    }

def remove_duplicate_products(products):
    """Remove duplicate products based on title similarity"""
    unique_products = []
    seen_titles = set()
    
    for product in products:
        # Simple duplicate detection based on first few words
        title_key = ' '.join(product['title'].lower().split()[:4])
        if title_key not in seen_titles:
            seen_titles.add(title_key)
            unique_products.append(product)
    
    return unique_products

def calculate_user_costs(data):
    """Calculate total user costs"""
    cost_price = float(data.get('cost_price', 0))
    shipping_fee = float(data.get('shipping_fee', 0))
    delivery_charge = float(data.get('delivery_charge', 0))
    
    total = cost_price + shipping_fee + delivery_charge
    
    return {
        'cost_price': cost_price,
        'shipping_fee': shipping_fee,
        'delivery_charge': delivery_charge,
        'total': round(total, 2)
    }

def calculate_price_recommendation(market_data, user_costs):
    """Calculate optimal price based on market data and costs"""
    products = market_data.get('products', [])
    market_avg = market_data.get('average_price', 0)
    total_cost = user_costs['total']
    
    if not products:
        # Fallback: 25% profit margin
        recommended_price = total_cost * 1.25
        confidence = "Low"
        cheaper_count = 0
        expensive_count = 0
    else:
        # Smart pricing strategy
        if market_avg > 0:
            # Position in competitive range (lower 30% of market)
            recommended_price = max(market_avg * 0.85, total_cost * 1.15)
        else:
            recommended_price = total_cost * 1.3
        
        # Count competitors
        cheaper_count = sum(1 for p in products if p['price'] < recommended_price)
        expensive_count = sum(1 for p in products if p['price'] > recommended_price)
        
        # Determine confidence based on data quality
        confidence = "High" if len(products) >= 10 else "Medium" if len(products) >= 5 else "Low"
    
    # Ensure minimum profit margin of 10%
    recommended_price = max(recommended_price, total_cost * 1.1)
    potential_profit = recommended_price - total_cost
    profit_percentage = (potential_profit / total_cost * 100) if total_cost > 0 else 0
    
    # Determine competitiveness
    total_competitors = cheaper_count + expensive_count
    if total_competitors == 0:
        competitiveness = "Unknown"
    elif cheaper_count / total_competitors < 0.25:
        competitiveness = "Very High"
    elif cheaper_count / total_competitors < 0.4:
        competitiveness = "High"
    elif cheaper_count / total_competitors < 0.6:
        competitiveness = "Medium"
    else:
        competitiveness = "Low"
    
    return {
        'recommended_price': round(recommended_price, 2),
        'potential_profit': round(potential_profit, 2),
        'profit_percentage': round(profit_percentage, 2),
        'cheaper_competitors': cheaper_count,
        'expensive_competitors': expensive_count,
        'competitiveness': competitiveness,
        'confidence': confidence
    }