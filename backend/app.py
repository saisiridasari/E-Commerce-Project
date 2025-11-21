from flask import Flask, jsonify
from flask_cors import CORS
from flask_pymongo import PyMongo
from pymongo import MongoClient
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Create Flask app
app = Flask(__name__)

# Enable CORS (so React can talk to Flask)
CORS(app)

# MongoDB configuration
app.config["MONGO_URI"] = "mongodb://localhost:27017/ecommerce_db"
mongo = PyMongo(app)

# Make mongo available to routes
app.mongo = mongo

# Helper function to convert ObjectId to string for JSON
def serialize_doc(doc):
    """Convert MongoDB document to JSON serializable format"""
    if doc and '_id' in doc:
        doc['_id'] = str(doc['_id'])
    return doc

# Make helper available globally
app.serialize_doc = serialize_doc

# ============================================
# BASIC ROUTES
# ============================================

@app.route('/')
def home():
    return jsonify({"message": "🚀 E-Commerce Backend API is running!"})

@app.route('/api/test')
def test():
    return jsonify({"message": "✅ API endpoint is working!"})

@app.route('/api/database-test')
def database_test():
    try:
        client = MongoClient('mongodb://localhost:27017/')
        db_names = client.list_database_names()
        return jsonify({
            "message": "🎉 Database connection successful!",
            "databases": db_names,
            "target_db": "ecommerce_db" in db_names
        })
    except Exception as e:
        return jsonify({
            "message": "❌ Database connection failed!",
            "error": str(e)
        }), 500

# ============================================
# IMPORT ROUTE BLUEPRINTS
# ============================================

from routes.products import products_bp
from routes.cart import cart_bp
from routes.orders import orders_bp

# Register blueprints
app.register_blueprint(products_bp, url_prefix='/api')
app.register_blueprint(cart_bp, url_prefix='/api')
app.register_blueprint(orders_bp, url_prefix='/api')

if __name__ == '__main__':
    print("🚀 Starting E-Commerce Backend Server...")
    print("📊 Available endpoints:")
    print("  • GET  /                     - Health check")
    print("  • GET  /api/test             - API test")
    print("  • GET  /api/database-test    - Database connection test")
    print("  • GET  /api/products         - Get all products")
    print("  • GET  /api/products/featured- Get featured products")
    print("  • POST /api/seed-electronics - Add sample products")
    print("  • POST /api/cart/add         - Add item to cart")
    print("  • GET  /api/cart/<user_id>   - Get user cart")
    print("  • POST /api/orders           - Create order")
    print("📍 Server running on: http://localhost:5000")
    print("🌐 CORS enabled for React frontend")
    print("=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
