from datetime import datetime
from bson import ObjectId

class Cart:
    def __init__(self, user_id):
        self.user_id = user_id
        self.items = []
        self.updated_at = datetime.now()
    
    def add_item(self, product_id, quantity, price):
        """Add item to cart or update quantity if exists"""
        product_id = str(product_id)  # Ensure string format
        
        # Check if item already exists
        for item in self.items:
            if str(item['product_id']) == product_id:
                item['quantity'] += quantity
                item['updated_at'] = datetime.now()
                self.updated_at = datetime.now()
                return
        
        # Add new item
        new_item = {
            'product_id': product_id,
            'quantity': quantity,
            'price': float(price),
            'added_at': datetime.now(),
            'updated_at': datetime.now()
        }
        self.items.append(new_item)
        self.updated_at = datetime.now()
    
    def remove_item(self, product_id):
        """Remove item from cart"""
        product_id = str(product_id)
        self.items = [item for item in self.items if str(item['product_id']) != product_id]
        self.updated_at = datetime.now()
    
    def update_quantity(self, product_id, quantity):
        """Update item quantity"""
        product_id = str(product_id)
        for item in self.items:
            if str(item['product_id']) == product_id:
                if quantity <= 0:
                    self.remove_item(product_id)
                else:
                    item['quantity'] = quantity
                    item['updated_at'] = datetime.now()
                    self.updated_at = datetime.now()
                break
    
    def get_total(self):
        """Calculate total cart value"""
        return sum(item['price'] * item['quantity'] for item in self.items)
    
    def get_item_count(self):
        """Get total number of items in cart"""
        return sum(item['quantity'] for item in self.items)
    
    def to_dict(self):
        """Convert cart to dictionary for MongoDB storage"""
        return {
            "user_id": self.user_id,
            "items": self.items,
            "updated_at": self.updated_at
        }
