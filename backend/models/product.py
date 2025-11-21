from datetime import datetime
from bson import ObjectId

class Product:
    def __init__(self, name, description, price, category, stock, images=None, featured=False):
        self.name = name
        self.description = description
        self.price = float(price)
        self.category = category
        self.stock = int(stock)
        self.images = images or []
        self.featured = featured
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
    
    def to_dict(self):
        """Convert product to dictionary for MongoDB storage"""
        return {
            "name": self.name,
            "description": self.description,
            "price": self.price,
            "category": self.category,
            "stock": self.stock,
            "images": self.images,
            "featured": self.featured,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
    
    @staticmethod
    def from_dict(data):
        """Create Product object from MongoDB document"""
        product = Product(
            name=data.get('name'),
            description=data.get('description'),
            price=data.get('price'),
            category=data.get('category'),
            stock=data.get('stock'),
            images=data.get('images', []),
            featured=data.get('featured', False)
        )
        product.created_at = data.get('created_at')
        product.updated_at = data.get('updated_at')
        return product
