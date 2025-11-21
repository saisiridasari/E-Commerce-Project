from flask import Blueprint, jsonify, request, current_app
from datetime import datetime
from bson import ObjectId
from models.product import Product

# Create products blueprint with /api prefix
products_bp = Blueprint('products', __name__, url_prefix='/api')

def get_sample_products():
    """Sample products data for seeding"""
    return [
        {
            "name": "iPhone 15 Pro Max",
            "description": "Latest iPhone with A17 Pro chip, 256GB storage, titanium design with Pro camera system",
            "price": 1199.99,
            "category": "smartphones",
            "stock": 25,
            "images": ["iphone-15-pro-max.jpg"],
            "featured": True,
            "brand": "Apple",
            "rating": 4.8,
            "reviewCount": 1247,
            "badge": "Editor's Choice",
            "originalPrice": 1299.99,
            "discount": 8
        },
        {
            "name": "Samsung Galaxy S24 Ultra",
            "description": "Samsung flagship with S Pen, 512GB storage, 200MP camera, AI features",
            "price": 1299.99,
            "category": "smartphones",
            "stock": 20,
            "images": ["galaxy-s24-ultra.jpg"],
            "featured": True,
            "brand": "Samsung",
            "rating": 4.7,
            "reviewCount": 892,
            "badge": "Best Camera",
            "originalPrice": 1399.99,
            "discount": 7
        },
        {
            "name": "MacBook Pro 16\" M3 Max",
            "description": "Powerful M3 Max chip, 36GB RAM, 1TB SSD, stunning Liquid Retina XDR display",
            "price": 2499.99,
            "category": "laptops",
            "stock": 15,
            "images": ["macbook-pro-16.jpg"],
            "featured": True,
            "brand": "Apple",
            "rating": 4.9,
            "reviewCount": 567,
            "badge": "Pro Choice",
            "originalPrice": 2799.99,
            "discount": 11
        },
        {
            "name": "Sony WH-1000XM5",
            "description": "Industry-leading noise canceling with 30-hour battery life",
            "price": 399.99,
            "category": "headphones",
            "stock": 45,
            "images": ["sony-wh1000xm5.jpg"],
            "featured": True,
            "brand": "Sony",
            "rating": 4.8,
            "reviewCount": 1534,
            "badge": "Best Noise Canceling",
            "originalPrice": 449.99,
            "discount": 11
        },
        {
            "name": "AirPods Pro 2nd Gen",
            "description": "Advanced noise cancellation with personalized spatial audio",
            "price": 249.99,
            "category": "headphones",
            "stock": 60,
            "images": ["airpods-pro-2.jpg"],
            "featured": True,
            "brand": "Apple",
            "rating": 4.7,
            "reviewCount": 3421,
            "badge": "Most Popular",
            "originalPrice": 299.99,
            "discount": 17
        },
        {
            "name": "iPad Pro 12.9\" M2",
            "description": "M2 chip, 128GB, Liquid Retina XDR display, Apple Pencil support",
            "price": 1099.99,
            "category": "tablets",
            "stock": 28,
            "images": ["ipad-pro-12.jpg"],
            "featured": True,
            "brand": "Apple",
            "rating": 4.8,
            "reviewCount": 612,
            "badge": "Creative Pro",
            "originalPrice": 1199.99,
            "discount": 8
        },
        {
            "name": "PlayStation 5 Pro",
            "description": "Enhanced performance gaming with 8K resolution support",
            "price": 699.99,
            "category": "gaming",
            "stock": 12,
            "images": ["ps5-pro.jpg"],
            "featured": True,
            "brand": "Sony",
            "rating": 4.8,
            "reviewCount": 1834,
            "badge": "Limited Edition",
            "originalPrice": 799.99,
            "discount": 13
        },
        {
            "name": "Apple Watch Ultra 2",
            "description": "Ultimate sports watch with precision dual-frequency GPS",
            "price": 799.99,
            "category": "smartwatches",
            "stock": 25,
            "images": ["apple-watch-ultra2.jpg"],
            "featured": True,
            "brand": "Apple",
            "rating": 4.8,
            "reviewCount": 445,
            "badge": "Adventure Ready",
            "originalPrice": 849.99,
            "discount": 6
        }
    ]

# ===============================
# PRODUCT ROUTES
# ===============================

@products_bp.route('/products', methods=['GET'])
def get_products():
    """Get all products with optional filtering"""
    try:
        # Get query parameters
        category = request.args.get('category')
        featured = request.args.get('featured')
        limit = request.args.get('limit', type=int)
        
        # Build MongoDB query
        query = {}
        if category:
            query['category'] = category
        if featured:
            query['featured'] = featured.lower() == 'true'
        
        # Execute query
        cursor = current_app.mongo.db.products.find(query)
        if limit:
            cursor = cursor.limit(limit)
        
        products = list(cursor)
        
        # Convert ObjectId to string for JSON serialization
        for product in products:
            product['_id'] = str(product['_id'])
        
        return jsonify({
            "status": "success",
            "message": "✅ Products retrieved successfully!",
            "count": len(products),
            "data": products
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "❌ Failed to retrieve products!",
            "error": str(e)
        }), 500

@products_bp.route('/products', methods=['POST'])
def create_product():
    """Add a single product to the database"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "status": "error",
                "message": "❌ No data provided!"
            }), 400
        
        # Validate required fields
        required_fields = ['name', 'description', 'price', 'category', 'stock']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            return jsonify({
                "status": "error",
                "message": f"❌ Missing required fields: {', '.join(missing_fields)}"
            }), 400
        
        # Check for duplicate product name
        existing_product = current_app.mongo.db.products.find_one({"name": data['name']})
        if existing_product:
            return jsonify({
                "status": "error",
                "message": f"❌ Product '{data['name']}' already exists!"
            }), 409  # Conflict status code
        
        # Create product document
        product_doc = {
            'name': data['name'],
            'description': data['description'],
            'price': float(data['price']),
            'category': data['category'],
            'stock': int(data['stock']),
            'images': data.get('images', []),
            'featured': data.get('featured', False),
            'brand': data.get('brand', ''),
            'rating': float(data.get('rating', 4.5)),
            'reviewCount': int(data.get('reviewCount', 0)),
            'badge': data.get('badge', ''),
            'originalPrice': float(data.get('originalPrice', data['price'])),
            'discount': int(data.get('discount', 0)),
            'createdAt': datetime.now(),
            'updatedAt': datetime.now()
        }
        
        # Insert product into database
        result = current_app.mongo.db.products.insert_one(product_doc)
        
        return jsonify({
            "status": "success",
            "message": "✅ Product added successfully!",
            "data": {
                "product_id": str(result.inserted_id),
                "product_name": data['name']
            }
        }), 201
        
    except ValueError as e:
        return jsonify({
            "status": "error",
            "message": "❌ Invalid data format!",
            "error": str(e)
        }), 400
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "❌ Failed to add product!",
            "error": str(e)
        }), 500

@products_bp.route('/products/<product_id>', methods=['GET'])
def get_product(product_id):
    """Get a single product by ID"""
    try:
        # Validate ObjectId format
        if not ObjectId.is_valid(product_id):
            return jsonify({
                "status": "error",
                "message": "❌ Invalid product ID format!"
            }), 400
        
        product = current_app.mongo.db.products.find_one({"_id": ObjectId(product_id)})
        
        if not product:
            return jsonify({
                "status": "error",
                "message": "❌ Product not found!"
            }), 404
        
        # Convert ObjectId to string
        product['_id'] = str(product['_id'])
        
        return jsonify({
            "status": "success",
            "message": "✅ Product retrieved successfully!",
            "data": product
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "❌ Failed to retrieve product!",
            "error": str(e)
        }), 500

@products_bp.route('/products/featured', methods=['GET'])
def get_featured_products():
    """Get all featured products"""
    try:
        featured_products = list(current_app.mongo.db.products.find({"featured": True}))
        
        # Convert ObjectIds to strings
        for product in featured_products:
            product['_id'] = str(product['_id'])
        
        return jsonify({
            "status": "success",
            "message": "✅ Featured products retrieved successfully!",
            "count": len(featured_products),
            "data": featured_products
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "❌ Failed to retrieve featured products!",
            "error": str(e)
        }), 500

@products_bp.route('/products/categories', methods=['GET'])
def get_categories():
    """Get all unique product categories"""
    try:
        categories = current_app.mongo.db.products.distinct("category")
        
        return jsonify({
            "status": "success",
            "message": "✅ Categories retrieved successfully!",
            "count": len(categories),
            "data": categories
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "❌ Failed to retrieve categories!",
            "error": str(e)
        }), 500

# ===============================
# ADMIN ROUTES
# ===============================

@products_bp.route('/products/seed', methods=['POST'])
def seed_products():
    """Seed database with sample products (clears existing data)"""
    try:
        # Clear existing products
        delete_result = current_app.mongo.db.products.delete_many({})
        print(f"🧹 Cleared {delete_result.deleted_count} existing products")
        
        # Get sample products
        sample_products = get_sample_products()
        
        # Prepare products for insertion
        products_to_insert = []
        for product_data in sample_products:
            product_doc = {
                'name': product_data['name'],
                'description': product_data['description'],
                'price': float(product_data['price']),
                'category': product_data['category'],
                'stock': int(product_data['stock']),
                'images': product_data['images'],
                'featured': product_data['featured'],
                'brand': product_data.get('brand', ''),
                'rating': float(product_data.get('rating', 4.5)),
                'reviewCount': int(product_data.get('reviewCount', 0)),
                'badge': product_data.get('badge', ''),
                'originalPrice': float(product_data.get('originalPrice', product_data['price'])),
                'discount': int(product_data.get('discount', 0)),
                'createdAt': datetime.now(),
                'updatedAt': datetime.now()
            }
            products_to_insert.append(product_doc)
        
        # Insert all products
        result = current_app.mongo.db.products.insert_many(products_to_insert)
        
        return jsonify({
            "status": "success",
            "message": "✅ Database seeded successfully!",
            "data": {
                "products_added": len(result.inserted_ids),
                "total_products": len(sample_products),
                "cleared_products": delete_result.deleted_count
            }
        }), 201
        
    except Exception as e:
        print(f"❌ Seeding error: {e}")
        return jsonify({
            "status": "error",
            "message": "❌ Failed to seed database!",
            "error": str(e)
        }), 500

@products_bp.route('/products/clear', methods=['DELETE'])
def clear_products():
    """Clear all products from database"""
    try:
        result = current_app.mongo.db.products.delete_many({})
        
        return jsonify({
            "status": "success",
            "message": "✅ All products cleared successfully!",
            "data": {
                "deleted_count": result.deleted_count
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "❌ Failed to clear products!",
            "error": str(e)
        }), 500

@products_bp.route('/products/stats', methods=['GET'])
def get_product_stats():
    """Get product statistics"""
    try:
        total_products = current_app.mongo.db.products.count_documents({})
        featured_products = current_app.mongo.db.products.count_documents({"featured": True})
        categories = current_app.mongo.db.products.distinct("category")
        
        # Get products by category
        category_stats = {}
        for category in categories:
            count = current_app.mongo.db.products.count_documents({"category": category})
            category_stats[category] = count
        
        return jsonify({
            "status": "success",
            "message": "✅ Statistics retrieved successfully!",
            "data": {
                "total_products": total_products,
                "featured_products": featured_products,
                "total_categories": len(categories),
                "categories": categories,
                "category_breakdown": category_stats
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "❌ Failed to retrieve statistics!",
            "error": str(e)
        }), 500

# ===============================
# UTILITY ROUTES
# ===============================

@products_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        current_app.mongo.db.products.find_one()
        
        return jsonify({
            "status": "success",
            "message": "✅ Products API is healthy!",
            "timestamp": datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "❌ Products API is unhealthy!",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500
