import io
from werkzeug.datastructures import FileStorage

from app.extensions import db
from app.models.administrator import Administrator
from app.models.product import Product
from app.models.inventory import InventoryItem
from app.models.order import Order
from app.security.file_security import validate_file_upload
from app.services.order_service import OrderService
from app.services.product_service import ProductService


def login(client, username="Admin", password="admin123"):
    return client.post("/auth/login", data={"username": username, "password": password})


def test_login_get_and_logout_post(client):
    assert client.get("/auth/login").status_code == 200
    login(client)
    client.post("/auth/change-password", data={
        "current_password": "admin123",
        "new_password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    })
    login(client, password="SecurePass123!")
    assert client.get("/auth/logout").status_code == 405
    response = client.post("/auth/logout", follow_redirects=True)
    assert response.request.path == "/auth/login"


def test_product_validation_and_inventory_repair(app, client):
    login(client)
    product, error = ProductService.create_product({
        "name": "Lamp", "sku": "lamp-1", "price": "12.5",
        "stock_quantity": "5", "min_stock_threshold": "1",
    }, administrator_id=1)
    assert product is None
    assert error

    product, error = ProductService.create_product({
        "name": "Lamp", "sku": "lamp-1", "price": "1200",
        "stock_quantity": "5", "min_stock_threshold": "1",
    }, administrator_id=1)
    assert error is None
    InventoryItem.query.filter_by(product_id=product.id).delete()
    db.session.commit()

    product, error = ProductService.update_product(product, {
        "name": "Lamp", "sku": "lamp-1", "price": "1300",
        "stock_quantity": "5", "min_stock_threshold": "2",
    }, administrator_id=1)
    assert error is None
    repaired = InventoryItem.query.filter_by(product_id=product.id).first()
    assert repaired is not None
    assert repaired.quantity == 5


def test_product_delete_preserves_order_history(app, client):
    login(client)
    product, error = ProductService.create_product({
        "name": "Old", "sku": "old-1", "price": 500,
        "stock_quantity": 2, "min_stock_threshold": 1,
    }, administrator_id=1)
    assert error is None
    order, error = OrderService.create_order({
        "customer_name": "Ali", "status": "pending",
    }, administrator_id=1, products=[{"product_id": product.id, "quantity": 1}])
    assert error is None

    assert ProductService.delete_product(product, administrator_id=1)
    db.session.expire_all()
    preserved = Order.query.get(order.id)
    assert preserved is not None
    item = preserved.items.first()
    assert item is not None
    assert item.product_id is None
    assert item.quantity == 1
    assert item.unit_price == 500


def test_order_lifecycle_reserves_and_restores_stock(app):
    product, error = ProductService.create_product({
        "name": "Stocked", "sku": "stock-1", "price": 100,
        "stock_quantity": 10, "min_stock_threshold": 1,
    })
    assert error is None
    order, error = OrderService.create_order({
        "customer_name": "Sara", "status": "pending",
    }, products=[{"product_id": product.id, "quantity": 3}])
    assert error is None
    db.session.refresh(product)
    assert product.stock_quantity == 7

    cancelled, error = OrderService.change_status(order, "cancelled")
    assert error is None
    db.session.refresh(product)
    assert product.stock_quantity == 10

    # Repeated cancellation must not restore stock twice.
    cancelled, error = OrderService.change_status(order, "cancelled")
    assert error is None
    db.session.refresh(product)
    assert product.stock_quantity == 10


def test_order_edit_rejects_invalid_items_without_changes(app):
    product, error = ProductService.create_product({
        "name": "Edit", "sku": "edit-1", "price": 200,
        "stock_quantity": 4, "min_stock_threshold": 1,
    })
    assert error is None
    order, error = OrderService.create_order({
        "customer_name": "Mehdi", "status": "pending",
    }, products=[{"product_id": product.id, "quantity": 1}])
    assert error is None

    updated, error = OrderService.update_order(order, {
        "customer_name": "Mehdi", "status": "pending",
        "products": [{"product_id": product.id, "quantity": -1}],
    })
    assert updated is None
    assert error
    db.session.refresh(order)
    assert order.items.first().quantity == 1


def test_sort_allowlists_and_file_categories(app):
    assert ProductService.get_products(sort_by="password_hash", sort_order="sideways").items == []
    assert validate_file_upload(FileStorage(stream=io.BytesIO(b"x"), filename="photo.png"))[0]
    assert not validate_file_upload(FileStorage(stream=io.BytesIO(b"x"), filename="bad.exe"))[0]


def test_admin_role_allowlist_and_configured_lockout(app):
    app.config["MAX_FAILED_LOGIN_ATTEMPTS"] = 2
    app.config["LOGIN_LOCKOUT_DURATION_MINUTES"] = 7
    admin = Administrator(username="locked", role="manager", is_active=True)
    admin.set_password("SecurePass123!")
    db.session.add(admin)
    db.session.commit()
    admin.record_failed_login()
    assert not admin.is_locked()
    admin.record_failed_login()
    assert admin.is_locked()
