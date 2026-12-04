"""Order business logic service."""

from app.extensions import db
from app.models.order import Order
from app.models.product import Product
from app.models.order_item import OrderItem
from app.services.logging_service import log_activity


class OrderService:
    @staticmethod
    def create_order(data: dict, administrator_id: int = None, products=None) -> tuple:
        """Create a new order.

        Args:
            data: Dict with customer_name, customer_phone, customer_address, description, status, channel
            administrator_id: ID of the administrator creating the order
            products: List of dicts with product_id and quantity

        Returns:
            (order, error_message)
        """
        # Generate order number
        last_order = Order.query.order_by(Order.id.desc()).first()
        if last_order:
            try:
                last_num = int(last_order.order_number.replace("#", ""))
                order_number = f"#{last_num + 1}"
            except (ValueError, AttributeError):
                order_number = f"#{Order.query.count() + 1}"
        else:
            order_number = "#1001"

        # Create order with basic info
        order = Order(
            order_number=order_number,
            customer_name=data.get("customer_name", "").strip(),
            customer_phone=data.get("customer_phone", "").strip() or None,
            customer_address=data.get("customer_address", "").strip() or None,
            description=data.get("description", "").strip() or None,
            status=data.get("status", "pending"),
            channel=data.get("channel", "website"),
            administrator_id=administrator_id,
        )

        # Validate and process products
        order_items = []
        total = 0

        # Track product IDs to prevent duplicates
        selected_product_ids = set()

        if products:
            for product_data in products:
                product_id = product_data.get("product_id")
                quantity = product_data.get("quantity", 1)

                # Validate product exists and is active
                product = Product.query.get(product_id)
                if not product:
                    return None, f"محصول با شناسه {product_id} پیدا نشد."

                # Validate quantity is a positive integer
                if quantity < 1:
                    return None, f"تعداد محصول {product.name} باید больше از ۰ باشد."

                if product.stock_quantity < quantity:
                    return None, f"موجودی کافی برای محصول {product.name} وجود ندارد. موجودی: {product.stock_quantity}"

                # Prevent duplicate product IDs in the same order
                if product_id in selected_product_ids:
                    return None, f"محصول {product.name} به صورت خاص انتخاب شده است. لطفاً کمیتی افزایش دهید یا آن را حذف کنید."

                selected_product_ids.add(product_id)

                # Snapshot the unit price at order time
                unit_price = product.price
                subtotal = unit_price * quantity

                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product_id,
                    quantity=quantity,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
                order_items.append(order_item)
                total += subtotal

        # Add order first to generate ID, then add items
        db.session.add(order)
        db.session.flush()  # Flush to generate order.id without full commit

        # Add all order items with the now-available order.id
        for item in order_items:
            item.order_id = order.id  # Ensure correct order_id
            db.session.add(item)

        # Calculate total from items (authoritative source)
        if order_items:
            total = sum(item.subtotal for item in order_items)
        order.total_amount = total

        db.session.commit()

        # Log activity
        log_activity(
            administrator_id=administrator_id,
            action="create_order",
            category="order",
            description=f"Order created: {order.order_number} with {len(order_items) if products else 0} product(s)",
            entity_type="order",
            entity_id=order.id,
        )

        return order, None

    @staticmethod
    def update_order(order: Order, data: dict, administrator_id: int = None) -> tuple:
        """Update an existing order.

        Args:
            order: The order to update
            data: Dict with customer_name, customer_phone, customer_address, description, status, channel
            administrator_id: ID of the administrator updating the order

        Returns:
            (order, error_message)
        """
        old_status = order.status

        # Update basic order fields
        order.customer_name = data.get("customer_name", order.customer_name).strip()
        order.customer_phone = data.get("customer_phone", order.customer_phone).strip() or None
        order.customer_address = data.get("customer_address", order.customer_address).strip() or None
        order.description = data.get("description", order.description).strip() or None
        order.status = data.get("status", order.status)
        order.channel = data.get("channel", order.channel)

        # Handle products if provided
        if "products" in data and data["products"] is not None:
            products = data["products"]
            # Remove existing items
            OrderItem.query.filter_by(order_id=order.id).delete()

            # Add new items
            order_items = []
            total = 0

            selected_product_ids = set()

            for product_data in products:
                product_id = product_data.get("product_id")
                quantity = product_data.get("quantity", 1)

                # Validate product exists
                product = Product.query.get(product_id)
                if not product:
                    db.session.rollback()
                    return None, f"محصول با شناسه {product_id} پیدا نشد."

                # Prevent duplicate product IDs
                if product_id in selected_product_ids:
                    db.session.rollback()
                    return None, f"محصول {product.name} تکراری است."

                selected_product_ids.add(product_id)

                # Snapshot the unit price at order time
                unit_price = product.price
                subtotal = unit_price * quantity

                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product_id,
                    quantity=quantity,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
                order_items.append(order_item)
                total += subtotal

            for item in order_items:
                db.session.add(item)

            order.total_amount = total
        else:
            # If no products provided, recalculate from existing items
            if order.items:
                order.total_amount = sum(item.subtotal for item in order.items)
            # Otherwise keep existing total_amount

        if order.total_amount < 0:
            return None, "مبلغ سفارش نمی‌تواند منفی باشد."

        db.session.commit()

        # Log activity
        log_activity(
            administrator_id=administrator_id,
            action="update_order",
            category="order",
            description=f"Order updated: {order.order_number}" + (
                f" (status changed from {old_status} to {order.status})"
                if old_status != order.status else ""
            ),
            entity_type="order",
            entity_id=order.id,
        )

        return order, None

    @staticmethod
    def change_status(order: Order, new_status: str, administrator_id: int = None) -> tuple:
        """Change only the order status.

        Returns (order, error_message).
        """
        valid_statuses = ["pending", "processing", "completed", "cancelled"]
        if new_status not in valid_statuses:
            return None, "وضعیت نامعتبر است."

        old_status = order.status
        order.status = new_status
        db.session.commit()

        log_activity(
            administrator_id=administrator_id,
            action="change_order_status",
            category="order",
            description=f"Order {order.order_number} status changed from {old_status} to {new_status}",
            entity_type="order",
            entity_id=order.id,
        )

        return order, None

    @staticmethod
    def delete_order(order: Order, administrator_id: int = None) -> bool:
        """Delete an order. Returns True on success."""
        order_number = order.order_number
        order_id = order.id
        db.session.delete(order)
        db.session.commit()

        log_activity(
            administrator_id=administrator_id,
            action="delete_order",
            category="order",
            description=f"Order deleted: {order_number}",
            entity_type="order",
            entity_id=order_id,
        )
        return True

    @staticmethod
    def get_order_by_id(order_id: int) -> Order:
        return Order.query.get(order_id)

    @staticmethod
    def get_orders(
        page=1,
        per_page=25,
        search=None,
        status_filter=None,
        date_from=None,
        date_to=None,
        sort_by="created_at",
        sort_order="desc",
    ):
        """Get paginated orders with filtering and sorting."""
        query = Order.query

        if search:
            like = f"%{search}%"
            query = query.filter(
                db.or_(
                    Order.customer_name.ilike(like),
                    Order.order_number.ilike(like),
                    Order.description.ilike(like),
                )
            )

        if status_filter:
            query = query.filter_by(status=status_filter)

        if date_from:
            query = query.filter(Order.created_at >= date_from)
        if date_to:
            query = query.filter(Order.created_at <= date_to)

        if sort_order == "asc":
            query = query.order_by(getattr(Order, sort_by).asc())
        else:
            query = query.order_by(getattr(Order, sort_by).desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def get_stats():
        """Get dashboard order statistics."""
        total = Order.query.count()
        pending = Order.query.filter_by(status="pending").count()
        processing = Order.query.filter_by(status="processing").count()
        completed = Order.query.filter_by(status="completed").count()
        cancelled = Order.query.filter_by(status="cancelled").count()

        total_sales = db.session.query(db.func.coalesce(db.func.sum(Order.total_amount), 0)).scalar() or 0

        return {
            "total": total,
            "pending": pending,
            "processing": processing,
            "completed": completed,
            "cancelled": cancelled,
            "total_sales": total_sales,
        }

    @staticmethod
    def get_recent_orders(limit=5):
        return Order.query.order_by(Order.created_at.desc()).limit(limit).all()

    @staticmethod
    def get_sales_by_date(date_from, date_to):
        """Get sales grouped by date for charts."""
        from sqlalchemy import func
        results = (
            db.session.query(
                func.date(Order.created_at).label("date"),
                func.count(Order.id).label("count"),
                func.coalesce(func.sum(Order.total_amount), 0).label("amount"),
            )
            .filter(Order.created_at >= date_from)
            .filter(Order.created_at <= date_to)
            .filter(Order.status == "completed")
            .group_by(func.date(Order.created_at))
            .order_by(func.date(Order.created_at).asc())
            .all()
        )
        return results