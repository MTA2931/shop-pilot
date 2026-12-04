import re

with open('e:\\Program\\Website\\shop-pilot\\app\\routes\\orders.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the create route - replace available_products = Product.query.all() with serialized version
old_create = "    # Pass available products to the template\n    from app.models.product import Product\n    available_products = Product.query.all()"

new_create = "    # Pass available products to the template - convert to serializable format\n    from app.models.product import Product\n    available_products = [\n        {\n            \"id\": product.id,\n            \"name\": product.name,\n            \"price\": product.price,\n        }\n        for product in Product.query.all()\n    ]"

if old_create in content:
    content = content.replace(old_create, new_create)
    print('Fixed create route')
else:
    print('Pattern not found for create route')

# Fix the edit route - replace available_products = Product.query.all() with serialized version
old_edit = "    # Pass available products to the template\n    from app.models.product import Product\n    available_products = Product.query.all()"

new_edit = "    # Pass available products to the template - convert to serializable format\n    from app.models.product import Product\n    available_products = [\n        {\n            \"id\": product.id,\n            \"name\": product.name,\n            \"price\": product.price,\n        }\n        for product in Product.query.all()\n    ]"

if old_edit in content:
    content = content.replace(old_edit, new_edit)
    print('Fixed edit route')
else:
    print('Pattern not found for edit route')

with open('e:\\Program\\Website\\shop-pilot\\app\\routes\\orders.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')
EOF
"