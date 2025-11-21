import requests
import json
import sys
import os
from data.sample_products import get_electronics_products
from datetime import datetime

# To:
API_BASE_URL = "http://localhost:5000/api"
PRODUCTS_ENDPOINT = f"{API_BASE_URL}/products"

def prepare_product_data(product_from_sample):
    """Convert sample product data to match your Product model structure"""
    return {
        "name": product_from_sample["name"],
        "description": product_from_sample["description"],
        "price": float(product_from_sample["price"]),
        "category": product_from_sample["category"],
        "stock": int(product_from_sample["stock"]),
        "images": product_from_sample.get("images", []),
        "featured": product_from_sample.get("featured", False),
        "brand": product_from_sample.get("brand", ""),
        "rating": product_from_sample.get("rating", 0),
        "reviewCount": product_from_sample.get("reviewCount", 0),
        "badge": product_from_sample.get("badge", ""),
        "originalPrice": product_from_sample.get("originalPrice", product_from_sample["price"]),
        "discount": product_from_sample.get("discount", 0)
    }

def add_single_product(product):
    """Add a single product to the database via API"""
    try:
        product_data = prepare_product_data(product)
        
        response = requests.post(PRODUCTS_ENDPOINT, json=product_data, timeout=10)
        
        if response.status_code == 201:
            print(f"✅ Successfully added: {product['name'][:40]}...")
            return True
        elif response.status_code == 400:
            print(f"⚠️  Product may already exist: {product['name'][:40]}...")
            return False
        else:
            print(f"❌ Failed to add {product['name'][:40]}...: HTTP {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {product['name'][:40]}...")
        return False
    except Exception as e:
        print(f"❌ Error: {product['name'][:40]}...")
        return False

def check_api_connection():
    """Simple API connection check"""
    try:
        response = requests.get(f"{API_BASE_URL}/products", timeout=5)
        if response.status_code == 200:
            try:
                data = response.json()
                
                # Handle different response formats
                if isinstance(data, str):
                    try:
                        data = json.loads(data)
                    except:
                        data = []
                
                if isinstance(data, list):
                    product_count = len(data)
                else:
                    product_count = 0
                
                print(f"✅ API connection successful!")
                print(f"📦 Current products in database: {product_count}")
                
                return True, product_count
                
            except Exception as e:
                print(f"✅ API connected, but couldn't count products: {e}")
                return True, 0
        else:
            print(f"❌ API returned status code: {response.status_code}")
            return False, 0
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Cannot connect to API: {e}")
        print("💡 Make sure your Flask server is running on http://localhost:5000")
        return False, 0

def show_available_products():
    """Display what products are available to add"""
    products = get_electronics_products()
    categories = {}
    
    for product in products:
        category = product["category"]
        if category not in categories:
            categories[category] = []
        categories[category].append(product["name"])
    
    print("\n📋 Available Products by Category:")
    print("-" * 60)
    for category, items in categories.items():
        print(f"📱 {category.upper()}: {len(items)} products")
        # Show first 3 products as examples
        examples = items[:3]
        print(f"   Examples: {', '.join(examples)}")
        if len(items) > 3:
            print(f"   ... and {len(items) - 3} more")
        print()
    
    print(f"📦 Total: {len(products)} products across {len(categories)} categories")
    return products, categories

def select_products_to_add():
    """Interactive product selection"""
    products = get_electronics_products()
    
    print("\n🎯 What would you like to add?")
    print("1. Add ALL products (recommended)")
    print("2. Add specific categories only")
    print("3. Add first 20 products")
    print("4. Add only featured products")
    print("5. Cancel")
    
    while True:
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == "1":
            return products
        
        elif choice == "2":
            categories = list(set(p["category"] for p in products))
            print(f"\nAvailable categories:")
            for i, cat in enumerate(categories, 1):
                count = len([p for p in products if p["category"] == cat])
                print(f"{i}. {cat} ({count} products)")
            
            selected_nums = input("\nEnter category numbers (comma-separated, e.g., 1,3,5): ")
            try:
                selected_indices = [int(x.strip()) - 1 for x in selected_nums.split(",")]
                selected_categories = [categories[i] for i in selected_indices if 0 <= i < len(categories)]
                selected_products = [p for p in products if p["category"] in selected_categories]
                print(f"Selected {len(selected_products)} products from {len(selected_categories)} categories")
                return selected_products
            except:
                print("Invalid selection, adding all products instead")
                return products
        
        elif choice == "3":
            return products[:20]
        
        elif choice == "4":
            featured = [p for p in products if p.get("featured", False)]
            print(f"Found {len(featured)} featured products")
            return featured
        
        elif choice == "5":
            return []
        
        else:
            print("Invalid choice, please enter 1-5")

def add_products_batch(products):
    """Add products with progress tracking"""
    if not products:
        print("No products to add!")
        return 0
    
    print(f"\n🚀 Adding {len(products)} products to your TechStore database...")
    print("=" * 60)
    
    successful = 0
    failed = 0
    
    for i, product in enumerate(products, 1):
        print(f"[{i:2d}/{len(products)}] ", end="")
        
        if add_single_product(product):
            successful += 1
        else:
            failed += 1
        
        # Show progress every 10 products
        if i % 10 == 0:
            print(f"\n📊 Progress: {i}/{len(products)} processed ({successful} successful, {failed} failed)")
    
    # Final summary
    print("\n" + "=" * 60)
    print("📊 ADDITION COMPLETE!")
    print("=" * 60)
    print(f"✅ Successfully added: {successful} products")
    print(f"❌ Failed to add: {failed} products")
    print(f"📦 Total processed: {len(products)} products")
    
    if successful > 0:
        print(f"\n🎉 Congratulations! Your TechStore now has {successful} new products!")
        print("🔄 Refresh your frontend to see the new products")
    
    if failed > 0:
        print(f"\n⚠️  {failed} products failed to add (likely duplicates or connection issues)")
    
    print("=" * 60)
    return successful

def main():
    """Main function to run the product addition process"""
    print("🏪 TechStore Product Addition Tool")
    print("=" * 60)
    print("This tool will help you add products to your TechStore database")
    print("=" * 60)
    
    # Step 1: Check API connection
    print("\n🔍 Step 1: Checking API connection...")
    api_ok, current_count = check_api_connection()
    
    if not api_ok:
        print("\n❌ Cannot proceed without API connection.")
        print("Please start your Flask server and try again.")
        print("\nTo start Flask server:")
        print("1. Open terminal in backend folder")
        print("2. Run: python app.py")
        return
    
    # Step 2: Show available products
    print(f"\n🔍 Step 2: Checking available products...")
    products, categories = show_available_products()
    
    # Step 3: Select products to add
    print(f"\n🎯 Step 3: Select products to add...")
    selected_products = select_products_to_add()
    
    if not selected_products:
        print("No products selected. Exiting...")
        return
    
    # Step 4: Final confirmation
    print(f"\n⚠️  CONFIRMATION")
    print("-" * 30)
    print(f"Current products in database: {current_count}")
    print(f"Products to be added: {len(selected_products)}")
    print(f"Expected total after addition: {current_count + len(selected_products)}")
    
    confirm = input(f"\nProceed with adding {len(selected_products)} products? (y/N): ").strip().lower()
    
    if confirm not in ['y', 'yes']:
        print("Operation cancelled.")
        return
    
    # Step 5: Add products
    print(f"\n🚀 Step 4: Adding products...")
    successful_count = add_products_batch(selected_products)
    
    # Final message
    if successful_count > 0:
        print(f"\n🎊 SUCCESS! Your TechStore is now much richer!")
        print("🔄 Next steps:")
        print("   1. Refresh your React frontend")
        print("   2. Test the new product catalog")
        print("   3. Consider adding search/filter features")
        print("   4. Implement user reviews and ratings")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        print("Please check your Flask server and try again.")
