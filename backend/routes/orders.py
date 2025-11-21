from flask import Blueprint, jsonify, request, current_app
from datetime import datetime
from bson import ObjectId
from models.order import Order
import random

orders_bp = Blueprint('orders', __name__)

@orders_bp.route('/orders', methods=['POST'])
def create_order():
    """Create new order from cart"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        shipping_address = data.get('shipping_address', {})
        payment_method = data.get('payment_method', 'pending')
        
        print(f"📦 Creating order for user: {user_id}")
        
        # Validate required fields
        if not user_id:
            return jsonify({"message": "❌ Missing user_id!"}), 400
        
        if not shipping_address:
            return jsonify({"message": "❌ Missing shipping address!"}), 400
        
        # Get user's cart
        cart_doc = current_app.mongo.db.carts.find_one({"user_id": user_id})
        if not cart_doc or not cart_doc.get('items'):
            return jsonify({"message": "❌ Cart is empty!"}), 400
        
        # Prepare order items with product details
        order_items = []
        total_amount = 0
        
        for cart_item in cart_doc['items']:
            try:
                product = current_app.mongo.db.products.find_one({"_id": ObjectId(cart_item['product_id'])})
                if product:
                    # Check stock availability
                    if product['stock'] < cart_item['quantity']:
                        return jsonify({
                            "message": f"❌ Insufficient stock for {product['name']}!",
                            "available": product['stock'],
                            "requested": cart_item['quantity']
                        }), 400
                    
                    item_total = cart_item['price'] * cart_item['quantity']
                    total_amount += item_total
                    
                    order_item = {
                        'product_id': cart_item['product_id'],
                        'product_name': product['name'],
                        'product_category': product['category'],
                        'product_brand': product.get('brand', ''),
                        'quantity': cart_item['quantity'],
                        'unit_price': cart_item['price'],
                        'total_price': item_total,
                        'product_image': product.get('images', [None])[0],
                        'product_description': product.get('description', '')
                    }
                    order_items.append(order_item)
            except Exception as item_error:
                print(f"Error processing order item: {item_error}")
                continue
        
        if not order_items:
            return jsonify({"message": "❌ No valid items in cart!"}), 400
        
        # Create order using our Order model
        order = Order(
            user_id=user_id,
            items=order_items,
            shipping_address=shipping_address,
            total=total_amount
        )
        
        # Generate order number
        order_number = f"ORD-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"
        
        # Prepare order document
        order_doc = order.to_dict()
        order_doc.update({
            'order_number': order_number,
            'payment_method': payment_method,
            'order_date': datetime.now(),
            'estimated_delivery': datetime.now().replace(day=datetime.now().day + 7),  # 7 days from now
            'tracking_number': f"TRK{random.randint(100000, 999999)}",
            'order_notes': data.get('order_notes', ''),
            'discount_applied': data.get('discount_applied', 0),
            'tax_amount': round(total_amount * 0.08, 2),  # 8% tax
            'shipping_cost': 0 if total_amount > 99 else 9.99
        })
        
        # Calculate final total with tax and shipping
        final_total = total_amount + order_doc['tax_amount'] + order_doc['shipping_cost'] - order_doc['discount_applied']
        order_doc['final_total'] = round(final_total, 2)
        
        # Insert order into database
        result = current_app.mongo.db.orders.insert_one(order_doc)
        order_id = str(result.inserted_id)
        
        # Update product stock
        for item in order_items:
            current_app.mongo.db.products.update_one(
                {"_id": ObjectId(item['product_id'])},
                {"$inc": {"stock": -item['quantity']}}
            )
        
        # Clear user's cart after successful order
        current_app.mongo.db.carts.delete_one({"user_id": user_id})
        
        print(f"✅ Order created successfully: {order_number}")
        
        return jsonify({
            "message": "✅ Order created successfully!",
            "order": {
                "order_id": order_id,
                "order_number": order_number,
                "total": round(total_amount, 2),
                "final_total": round(final_total, 2),
                "items_count": len(order_items),
                "status": "pending",
                "tracking_number": order_doc['tracking_number'],
                "estimated_delivery": order_doc['estimated_delivery'].isoformat(),
                "created_at": datetime.now().isoformat()
            }
        }), 201
        
    except Exception as e:
        print(f"❌ Error creating order: {e}")
        return jsonify({
            "message": "❌ Failed to create order!",
            "error": str(e)
        }), 500

@orders_bp.route('/orders/<user_id>', methods=['GET'])
def get_user_orders(user_id):
    """Get all orders for a user"""
    try:
        # Get query parameters for pagination and filtering
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        status = request.args.get('status')
        
        # Build query
        query = {"user_id": user_id}
        if status:
            query['status'] = status
        
        # Calculate skip for pagination
        skip = (page - 1) * limit
        
        # Get orders with pagination
        orders = list(current_app.mongo.db.orders.find(query).skip(skip).limit(limit))
        total_orders = current_app.mongo.db.orders.count_documents(query)
        
        # Convert ObjectId to string and format dates
        for order in orders:
            order['_id'] = str(order['_id'])
            if 'created_at' in order and hasattr(order['created_at'], 'isoformat'):
                order['created_at'] = order['created_at'].isoformat()
            if 'updated_at' in order and hasattr(order['updated_at'], 'isoformat'):
                order['updated_at'] = order['updated_at'].isoformat()
            if 'order_date' in order and hasattr(order['order_date'], 'isoformat'):
                order['order_date'] = order['order_date'].isoformat()
            if 'estimated_delivery' in order and hasattr(order['estimated_delivery'], 'isoformat'):
                order['estimated_delivery'] = order['estimated_delivery'].isoformat()
        
        # Sort by creation date (newest first)
        orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return jsonify({
            "message": "✅ Orders retrieved successfully!",
            "count": len(orders),
            "total_orders": total_orders,
            "page": page,
            "limit": limit,
            "total_pages": (total_orders + limit - 1) // limit,
            "orders": orders
        })
        
    except Exception as e:
        print(f"❌ Error getting user orders: {e}")
        return jsonify({
            "message": "❌ Failed to retrieve orders!",
            "error": str(e)
        }), 500

@orders_bp.route('/orders/detail/<order_id>', methods=['GET'])
def get_order_detail(order_id):
    """Get detailed information for a specific order"""
    try:
        order = current_app.mongo.db.orders.find_one({"_id": ObjectId(order_id)})
        
        if not order:
            return jsonify({"message": "❌ Order not found!"}), 404
        
        order['_id'] = str(order['_id'])
        
        # Format dates
        date_fields = ['created_at', 'updated_at', 'order_date', 'estimated_delivery']
        for field in date_fields:
            if field in order and hasattr(order[field], 'isoformat'):
                order[field] = order[field].isoformat()
        
        # Get detailed product information for each item
        for item in order.get('items', []):
            try:
                product = current_app.mongo.db.products.find_one({"_id": ObjectId(item['product_id'])})
                if product:
                    item['current_product_info'] = {
                        'name': product['name'],
                        'current_price': product['price'],
                        'current_stock': product['stock'],
                        'still_available': product['stock'] > 0
                    }
            except:
                item['current_product_info'] = None
        
        return jsonify({
            "message": "✅ Order details retrieved successfully!",
            "order": order
        })
        
    except Exception as e:
        print(f"❌ Error getting order details: {e}")
        return jsonify({
            "message": "❌ Failed to retrieve order details!",
            "error": str(e)
        }), 500

@orders_bp.route('/orders/status/<order_id>', methods=['PUT'])
def update_order_status(order_id):
    """Update order status (for admin use)"""
    try:
        data = request.get_json()
        new_status = data.get('status')
        update_notes = data.get('notes', '')
        
        valid_statuses = ["pending", "confirmed", "processing", "shipped", "out_for_delivery", "delivered", "cancelled", "refunded"]
        if new_status not in valid_statuses:
            return jsonify({
                "message": "❌ Invalid status!",
                "valid_statuses": valid_statuses
            }), 400
        
        # Prepare update data
        update_data = {
            "status": new_status,
            "updated_at": datetime.now()
        }
        
        # Add status-specific fields
        if new_status == "shipped":
            update_data["shipped_date"] = datetime.now()
            update_data["tracking_number"] = data.get('tracking_number', f"TRK{random.randint(100000, 999999)}")
        elif new_status == "delivered":
            update_data["delivered_date"] = datetime.now()
        elif new_status == "cancelled":
            update_data["cancelled_date"] = datetime.now()
            update_data["cancellation_reason"] = data.get('cancellation_reason', 'No reason provided')
        
        if update_notes:
            update_data["status_notes"] = update_notes
        
        result = current_app.mongo.db.orders.update_one(
            {"_id": ObjectId(order_id)},
            {"$set": update_data}
        )
        
        if result.matched_count == 0:
            return jsonify({"message": "❌ Order not found!"}), 404
        
        # If order is cancelled, restore product stock
        if new_status == "cancelled":
            order = current_app.mongo.db.orders.find_one({"_id": ObjectId(order_id)})
            if order and order.get('items'):
                for item in order['items']:
                    current_app.mongo.db.products.update_one(
                        {"_id": ObjectId(item['product_id'])},
                        {"$inc": {"stock": item['quantity']}}
                    )
        
        return jsonify({
            "message": f"✅ Order status updated to '{new_status}'!",
            "order_id": order_id,
            "new_status": new_status,
            "updated_at": datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"❌ Error updating order status: {e}")
        return jsonify({
            "message": "❌ Failed to update order status!",
            "error": str(e)
        }), 500

@orders_bp.route('/orders/cancel/<order_id>', methods=['PUT'])
def cancel_order(order_id):
    """Cancel an order (for customer use)"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        cancellation_reason = data.get('reason', 'Customer requested cancellation')
        
        if not user_id:
            return jsonify({"message": "❌ Missing user_id!"}), 400
        
        # Find the order and verify it belongs to the user
        order = current_app.mongo.db.orders.find_one({
            "_id": ObjectId(order_id),
            "user_id": user_id
        })
        
        if not order:
            return jsonify({"message": "❌ Order not found or access denied!"}), 404
        
        # Check if order can be cancelled
        if order['status'] in ['delivered', 'cancelled', 'refunded']:
            return jsonify({
                "message": f"❌ Cannot cancel order with status '{order['status']}'!",
                "current_status": order['status']
            }), 400
        
        # Update order status to cancelled
        result = current_app.mongo.db.orders.update_one(
            {"_id": ObjectId(order_id)},
            {
                "$set": {
                    "status": "cancelled",
                    "cancelled_date": datetime.now(),
                    "cancellation_reason": cancellation_reason,
                    "updated_at": datetime.now()
                }
            }
        )
        
        # Restore product stock
        if order.get('items'):
            for item in order['items']:
                current_app.mongo.db.products.update_one(
                    {"_id": ObjectId(item['product_id'])},
                    {"$inc": {"stock": item['quantity']}}
                )
        
        return jsonify({
            "message": "✅ Order cancelled successfully!",
            "order_id": order_id,
            "order_number": order.get('order_number'),
            "cancelled_at": datetime.now().isoformat(),
            "refund_info": "Refund will be processed within 3-5 business days"
        })
        
    except Exception as e:
        print(f"❌ Error cancelling order: {e}")
        return jsonify({
            "message": "❌ Failed to cancel order!",
            "error": str(e)
        }), 500

@orders_bp.route('/orders/track/<order_number>', methods=['GET'])
def track_order(order_number):
    """Track order by order number"""
    try:
        order = current_app.mongo.db.orders.find_one({"order_number": order_number})
        
        if not order:
            return jsonify({"message": "❌ Order not found!"}), 404
        
        # Create tracking timeline
        tracking_timeline = []
        
        # Order placed
        if order.get('created_at'):
            tracking_timeline.append({
                "status": "Order Placed",
                "date": order['created_at'].isoformat() if hasattr(order['created_at'], 'isoformat') else str(order['created_at']),
                "description": "Your order has been received and is being processed",
                "completed": True
            })
        
        # Order confirmed
        if order.get('status') in ['confirmed', 'processing', 'shipped', 'out_for_delivery', 'delivered']:
            tracking_timeline.append({
                "status": "Order Confirmed",
                "date": order.get('updated_at', order.get('created_at')),
                "description": "Your order has been confirmed and is being prepared",
                "completed": True
            })
        
        # Processing
        if order.get('status') in ['processing', 'shipped', 'out_for_delivery', 'delivered']:
            tracking_timeline.append({
                "status": "Processing",
                "date": order.get('updated_at'),
                "description": "Your items are being picked and packed",
                "completed": True
            })
        
        # Shipped
        if order.get('shipped_date') or order.get('status') in ['shipped', 'out_for_delivery', 'delivered']:
            tracking_timeline.append({
                "status": "Shipped",
                "date": order.get('shipped_date', order.get('updated_at')),
                "description": f"Your order is on the way. Tracking: {order.get('tracking_number', 'N/A')}",
                "completed": order.get('status') in ['shipped', 'out_for_delivery', 'delivered']
            })
        
        # Out for delivery
        if order.get('status') in ['out_for_delivery', 'delivered']:
            tracking_timeline.append({
                "status": "Out for Delivery",
                "date": order.get('updated_at'),
                "description": "Your order is out for delivery",
                "completed": order.get('status') == 'delivered'
            })
        
        # Delivered
        if order.get('delivered_date') or order.get('status') == 'delivered':
            tracking_timeline.append({
                "status": "Delivered",
                "date": order.get('delivered_date', order.get('updated_at')),
                "description": "Your order has been delivered successfully",
                "completed": order.get('status') == 'delivered'
            })
        
        return jsonify({
            "message": "✅ Order tracking retrieved successfully!",
            "order_number": order_number,
            "current_status": order['status'],
            "tracking_number": order.get('tracking_number'),
            "estimated_delivery": order.get('estimated_delivery'),
            "tracking_timeline": tracking_timeline,
            "order_summary": {
                "total_items": len(order.get('items', [])),
                "total_amount": order.get('final_total', order.get('total')),
                "order_date": order.get('order_date', order.get('created_at'))
            }
        })
        
    except Exception as e:
        print(f"❌ Error tracking order: {e}")
        return jsonify({
            "message": "❌ Failed to track order!",
            "error": str(e)
        }), 500

@orders_bp.route('/orders/all', methods=['GET'])
def get_all_orders():
    """Get all orders (admin view)"""
    try:
        # Get query parameters for filtering
        status = request.args.get('status')
        limit = int(request.args.get('limit', 50))
        page = int(request.args.get('page', 1))
        sort_by = request.args.get('sort_by', 'created_at')
        sort_order = request.args.get('sort_order', 'desc')
        
        # Build query
        query = {}
        if status:
            query['status'] = status
        
        # Calculate skip for pagination
        skip = (page - 1) * limit
        
        # Build sort criteria
        sort_criteria = [(sort_by, -1 if sort_order == 'desc' else 1)]
        
        orders = list(current_app.mongo.db.orders.find(query).sort(sort_criteria).skip(skip).limit(limit))
        total_orders = current_app.mongo.db.orders.count_documents(query)
        
        # Format orders
        for order in orders:
            order['_id'] = str(order['_id'])
            date_fields = ['created_at', 'updated_at', 'order_date', 'estimated_delivery']
            for field in date_fields:
                if field in order and hasattr(order[field], 'isoformat'):
                    order[field] = order[field].isoformat()
        
        # Get summary statistics
        status_counts = {}
        all_statuses = current_app.mongo.db.orders.distinct('status')
        for status in all_statuses:
            status_counts[status] = current_app.mongo.db.orders.count_documents({'status': status})
        
        return jsonify({
            "message": "✅ All orders retrieved successfully!",
            "count": len(orders),
            "total_orders": total_orders,
            "page": page,
            "limit": limit,
            "total_pages": (total_orders + limit - 1) // limit,
            "status_summary": status_counts,
            "orders": orders
        })
        
    except Exception as e:
        print(f"❌ Error getting all orders: {e}")
        return jsonify({
            "message": "❌ Failed to retrieve orders!",
            "error": str(e)
        }), 500

@orders_bp.route('/orders/stats', methods=['GET'])
def get_order_stats():
    """Get order statistics (admin dashboard)"""
    try:
        # Get date range from query params
        from_date = request.args.get('from_date')
        to_date = request.args.get('to_date')
        
        # Build date filter
        date_filter = {}
        if from_date:
            date_filter['$gte'] = datetime.fromisoformat(from_date)
        if to_date:
            date_filter['$lte'] = datetime.fromisoformat(to_date)
        
        query = {}
        if date_filter:
            query['created_at'] = date_filter
        
        # Get basic stats
        total_orders = current_app.mongo.db.orders.count_documents(query)
        
        # Revenue calculation
        pipeline = [
            {"$match": query},
            {"$group": {
                "_id": None,
                "total_revenue": {"$sum": "$final_total"},
                "average_order_value": {"$avg": "$final_total"}
            }}
        ]
        revenue_stats = list(current_app.mongo.db.orders.aggregate(pipeline))
        
        # Status breakdown
        status_pipeline = [
            {"$match": query},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]
        status_breakdown = list(current_app.mongo.db.orders.aggregate(status_pipeline))
        
        # Top selling products
        top_products_pipeline = [
            {"$match": query},
            {"$unwind": "$items"},
            {"$group": {
                "_id": "$items.product_name",
                "total_sold": {"$sum": "$items.quantity"},
                "revenue": {"$sum": "$items.total_price"}
            }},
            {"$sort": {"total_sold": -1}},
            {"$limit": 10}
        ]
        top_products = list(current_app.mongo.db.orders.aggregate(top_products_pipeline))
        
        return jsonify({
            "message": "✅ Order statistics Retrieved successfully!",
            "stats": {
                "total_orders": total_orders,
                "total_revenue": revenue_stats[0]["total_revenue"] if revenue_stats else 0,
                "average_order_value": round(revenue_stats[0]["average_order_value"], 2) if revenue_stats else 0,
                "status_breakdown": {item["_id"]: item["count"] for item in status_breakdown},
                "top_products": top_products
            }
        })
        
    except Exception as e:
        print(f"❌ Error getting order statistics: {e}")
        return jsonify({
            "message": "❌ Failed to retrieve order statistics!",
            "error": str(e)
        }), 500
