# E-Com Price Genius Backend

A streamlined backend API for an E-commerce price prediction system where sellers upload product images to get instant market price predictions and profit estimates. Built with Flask, MongoDB, and AI-powered image analysis.

## 🚀 Features

- **Image-Based Price Prediction** - Upload product images to get instant price predictions from market data
- **AI-Powered Product Recognition** - Extract product names and details from uploaded images
- **Web Scraping Integration** - Scrape competitor prices from online marketplaces
- **Profit Estimation** - Calculate profit margins and suggested selling prices
- **User Authentication & Authorization** - JWT-based auth with role-based access (Admin/Seller)
- **Admin Analytics Dashboard** - Comprehensive analytics on predictions, users, and market trends
- **RESTful API** - Well-structured REST API with consistent response format

## 🛠 Tech Stack

- **Framework**: Flask with Blueprints
- **Database**: MongoDB Atlas
- **Authentication**: JWT (flask-jwt-extended)
- **AI/Image Processing**: Ready for Google Vision API, AWS Rekognition, or custom ML models
- **Web Scraping**: BeautifulSoup, Selenium (production-ready)
- **Validation**: Marshmallow schemas
- **Rate Limiting**: Flask-Limiter
- **Testing**: Pytest

## 📁 Project Structure

```
ecom-price-backend/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── extensions.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── user.py              # User model with ADMIN/SELLER roles
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py              # JWT authentication
│   │   ├── predict.py           # Image upload & prediction endpoint
│   │   └── admin.py             # Admin dashboard & user management
│   ├── services/
│   │   ├── __init__.py
│   │   └── scraping_service.py  # Image analysis & web scraping
│   ├── schemas/
│   │   └── marshmallow_schemas.py  # Request validation schemas
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── helpers.py
│   │   ├── validators.py
│   │   └── responses.py
│   └── resources/
│       └── __init__.py          # Blueprint registration
├── uploads/                     # Temporary image storage
├── tests/                       # Test files
├── scripts/
│   ├── run_dev.sh
│   ├── run_train.sh
│   └── seed_db.py
├── requirements.txt
├── .env.example
├── postman_collection.json
└── README.md
```

## 🏁 Quick Start

### Prerequisites

- Python 3.10+
- MongoDB Atlas account (or local MongoDB)
- Virtual environment tool

### Installation

1. **Clone and setup**:
   ```bash
   git clone <repository-url>
   cd ecom-price-backend
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment setup**:
   ```bash
   cp .env.example .env
   # Edit .env with your MongoDB URI and other settings
   ```

5. **Seed database** (optional):
    ```bash
    python scripts/seed_db.py
    ```

7. **Run the application**:
   ```bash
   # Using the script
   ./scripts/run_dev.sh

   # Or manually
   export FLASK_APP=run.py
   export FLASK_ENV=development
   flask run --host=0.0.0.0 --port=5000
   ```

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-key-here
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/ecom_db
MODEL_PATH=./ml/models/model.joblib
UPLOAD_FOLDER=./uploads
MAX_CONTENT_LENGTH=16777216
```

### MongoDB Setup

1. Create a MongoDB Atlas cluster or use local MongoDB
2. Create database: `ecom_db`
3. Update `MONGODB_URI` in your `.env` file
   Username: toneshack71_db_user
   Passowrd: 7slpteuFYVqbJVpD

## 📚 API Documentation

### Authentication Endpoints

- `POST /api/auth/register` - Register new user (SELLER or ADMIN role)
- `POST /api/auth/login` - User login with JWT tokens
- `GET /api/auth/me` - Get current user profile

### Prediction Endpoints

- `POST /api/predict/upload` - **Main Feature**: Upload product image and get price prediction
  - Input: Image file + optional cost parameters
  - Output: Product name, market prices, seller links, profit estimation

### Admin Endpoints

- `GET /api/admin/users` - List all users with roles
- `PUT /api/admin/users/<id>` - Update user role
- `DELETE /api/admin/users/<id>` - Delete user
- `GET /api/admin/analytics` - Comprehensive analytics dashboard
- `GET /api/admin/predictions` - Full prediction history

## 🧪 Testing

Run the test suite:

```bash
pytest
```

Run with coverage:

```bash
pytest --cov=app --cov-report=html
```

## 🤖 AI & Image Processing

### Image Analysis
The system uses AI-powered image recognition to:
- Extract product names from uploaded images
- Identify product categories
- Analyze visual features for better predictions

### Web Scraping
Automatically scrapes competitor prices from:
- Amazon, eBay, Walmart
- Google Shopping results
- Local marketplace data

### Prediction Flow

1. **Image Upload**: User uploads product image
2. **AI Analysis**: Extract product name and features
3. **Web Scraping**: Gather competitor pricing data
4. **Price Prediction**: Calculate optimal selling price
5. **Profit Estimation**: Compute margins (if costs provided)

### Prediction Input

```json
// Form data with image file + optional parameters
{
  "image": "<product_image_file>",
  "cost_price": 25.00,        // Optional
  "delivery_charge": 5.00,    // Optional
  "shipping_fee": 3.00        // Optional
}
```

### Prediction Output

```json
{
  "success": true,
  "message": "Price prediction completed",
  "data": {
    "product_name": "Wireless Headphones",
    "scraped_prices": [29.99, 34.99, 31.99, 27.99, 33.99],
    "predicted_price": 32.99,
    "seller_links": [
      "https://amazon.com/dp/mock123",
      "https://ebay.com/itm/mock456",
      "https://walmart.com/ip/mock789"
    ],
    "profit_estimation": "+7.99",    // If costs provided
    "profit_percentage": "24.2%"     // If costs provided
  }
}
```

## 🔒 Security

- JWT token authentication
- Password hashing with bcrypt
- Rate limiting on prediction endpoints
- Input validation and sanitization
- CORS support (configure as needed)

## 📝 Response Format

All API responses follow a consistent format:

```json
{
  "success": true|false,
  "message": "Response message",
  "data": { ... } | null,
  "errors": { ... } | null
}
```

## 🛠 Development Scripts

- `scripts/run_dev.sh` - Start development server
- `scripts/seed_db.py` - Seed database with sample users

## 🔍 Monitoring & Logging

- Rotating file handler for application logs
- Request/response logging
- Error tracking and handling

## 📋 Postman Collection

Import `postman_collection.json` into Postman for API testing.

### Environment Variables in Postman

- `base_url`: `http://localhost:5000`
- `access_token`: JWT access token
- `refresh_token`: JWT refresh token

### Key API Examples

#### Register Admin User
```json
POST {{base_url}}/api/auth/register
{
  "name": "Admin User",
  "email": "admin@example.com",
  "password": "admin123",
  "role": "ADMIN"
}
```

#### Upload Image for Prediction
```json
POST {{base_url}}/api/predict/upload
Content-Type: multipart/form-data

- image: <upload_product_image>
- cost_price: 25.00 (optional)
- delivery_charge: 5.00 (optional)
- shipping_fee: 3.00 (optional)
```

#### Get Analytics Dashboard
```json
GET {{base_url}}/api/admin/analytics
Authorization: Bearer {{access_token}}
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 📞 Support

For questions or issues, please create an issue in the repository.

## 🔄 Production Deployment

### Environment Setup
- Use MongoDB Atlas for production database
- Configure proper image storage (AWS S3, Cloudinary, etc.)
- Set up proper logging and monitoring
- Enable HTTPS and security headers

### AI Integration
- Replace mock image analysis with real AI services
- Implement proper web scraping with rate limiting
- Add caching for scraped data
- Set up background job processing for heavy operations

### Scaling Considerations
- Implement Redis for session storage and caching
- Use load balancers for multiple instances
- Set up proper error monitoring (Sentry, etc.)
- Implement API rate limiting per user

---

**Note**: This is a production-ready backend focused on image-based price prediction. The system is designed for easy integration with mobile/web frontends and can scale to handle high-volume prediction requests.