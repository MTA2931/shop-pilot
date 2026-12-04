import sys
sys.path.insert(0, 'e:\\Program\\Website\\shop-pilot\\app')

from app import create_app
import json

app = create_app()

with app.app_context():
    from app.models.product import Product
    print('Product count:', Product.query.count())
    products = Product.query.all()
    
    # Simulate what the route does
    available_products = Product.query.all()
    
    print("\n--- Available products from query ---")
    for p in available_products:
        print(f"  Product id={p.id}, name={p.name}")
    
    print("\n--- JSON serialization (as template does) ---")
    # Proper Jinja2 tojson simulation - serialize id and name
    json_str = json.dumps([{"id": p.id, "name": p.name} for p in available_products])
    print(json_str)
    
    # What the template JavaScript would get
    print("\n--- JavaScript availableProducts variable ---")
    print(f"var availableProducts = {json_str};")
    
    # Simulate the forEach loop
    print("\n--- Options that would be created ---")
    for p in available_products:
        print(f"  <option value=\"{p.id}\">{p.name}</option>")