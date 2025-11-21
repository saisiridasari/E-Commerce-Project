from datetime import datetime
from bson import ObjectId

class Order:
    def __init__(self, user_id, items, shipping_address, total):
        self.user_id = user_id
        self.items = items  # List of order items
        self.shipping_address = shipping_address
        self.total = float(total)
        self.status = "pending"  # pending, confirmed, shipped, delivered, cancelled
        self.payment_status = "pending"  # pending, paid, failed, refunded
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
    
    def update_status(self, status):
        """Update order status"""
        valid_statuses = ["pending", "confirmed", "shipped", "delivered", "cancelled"]
        if status in valid_statuses:
            self.status = status
            self.updated_at = datetime.now()
    
    def update_payment_status(self, payment_status):
        """Update payment status"""
        valid_statuses = ["pending", "paid", "failed", "refunded"]
        if payment_status in valid_statuses:
            self.payment_status = payment_status
            self.updated_at = datetime.now()
    
    def to_dict(self):
        """Convert order to dictionary for MongoDB storage"""
        return {
            "user_id": self.user_id,
            "items": self.items,
            "shipping_address": self.shipping_address,
            "total": self.total,
            "status": self.status,
            "payment_status": self.payment_status,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
