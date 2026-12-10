"""Order business logic service."""

from app.extensions import db
from app.models.order import Order
from app.models.product import Product
from app.models.order_item import OrderItem
from app.services.logging_service import log_activity


class OrderService:
    RESERVES_STOCK = {"pending", "processing", "completed"}

    @staticmethod
    def _validate_items(products):
        """Validate and snapshot a complete order item list without changing state."""
        if products is None:
            return [], None
        validated = []
        seen = set()
        for product_data in products:
            try:
                product_id = int(product_data.get("product_id"))
                quantity = int(product_data.get("quantity"))
            except (TypeError, ValueError, AttributeError):
                return None, "شناسه یا تعداد محصول نامعتبر است."
            if quantity <= 0:
                return None, "تعداد هر محصول باید بزرگ‌تر از صفر باشد."
            if product_id in seen:
                return None, "یک محصول بیش از یک بار در سفارش انتخاب شده است."
            seen.add(product_id)
            product = Product.query.get(product_id)
            if not product:
                return None, f"محصول با شناسه {product_id} پیدا نشد."
            validated.append((product, quantity))
        return validated, None

    @staticmethod
    def _ensure_inventory_item(product):
        from app.models.inventory import InventoryItem
        item = InventoryItem.query.filter_by(product_id=product.id).first()
        if not item:
            item = InventoryItem(
                product_id=product.id,
                sku=product.sku,
                name=product.name,
                quantity=product.stock_quantity,
                min_threshold=product.min_stock_threshold,
            )
            db.session.add(item)
            db.session.flush()
        return item

    @staticmethod
    def _apply_stock_delta(order, product, delta, administrator_id, reason):
        """Apply a positive increase or negative decrease to both stock representations."""
        from app.models.inventory import InventoryItem, InventoryMovement
        inventory = OrderService._ensure_inventory_item(product)
        before = inventory.quantity
        after = before + delta
        if after < 0:
            raise ValueError(f"موجودی کافی برای محصول {product.name} وجود ندارد.")
        inventory.quantity = after
        inventory.last_adjusted_at = db.func.current_timestamp()
        inventory.last_adjusted_by = administrator_id
        product.stock_quantity = after
        db.session.add(InventoryMovement(
            product_id=product.id,
            sku=product.sku,
            movement_type="decrease" if delta < 0 else "increase",
            quantity_change=delta,
            quantity_before=before,
            quantity_after=after,
            reason=reason,
            administrator_id=administrator_id,
        ))
    @staticmethod
    def create_order(data: dict, administrator_id: int = None, products=None) -> tuple:
        """Create an order atomically and reserve stock for non-cancelled orders."""
        customer_name = data.get("customer_name", "").strip()
        if not customer_name:
            return None, "نام مشتری الزامی است."
        status = data.get("status", "pending")
        if status not in Order.STATUSES:
            return None, "وضعیت سفارش نامعتبر است."
        validated, error = OrderService._validate_items(products)
        if error:
            return None, error

        for _ in range(20):
            existing_numbers = [row[0] for row in db.session.query(Order.order_number).all()]
            numeric_suffixes = []
            for existing in existing_numbers:
                try:
                    numeric_suffixes.append(int(str(existing).replace("#", "")))
                except (TypeError, ValueError):
                    pass
            order_number = f"#{max(numeric_suffixes, default=1000) + 1}"
            try:
                order = Order(
                    order_number=order_number,
                    customer_name=customer_name,
                    customer_phone=data.get("customer_phone", "").strip() or None,
                    customer_address=data.get("customer_address", "").strip() or None,
                    description=data.get("description", "").strip() or None,
                    status=status,
                    channel=data.get("channel", "website"),
                    administrator_id=administrator_id,
                )
                db.session.add(order)
                db.session.flush()
                total = 0
                for product, quantity in validated:
                    if status in OrderService.RESERVES_STOCK:
                        try:
                            OrderService._apply_stock_delta(order, product, -quantity, administrator_id, f"رزرو موجودی برای سفارش {order_number}")
                        except ValueError as exc:
                            db.session.rollback()
                            return None, str(exc)
                    subtotal = product.price * quantity
                    db.session.add(OrderItem(order_id=order.id, product_id=product.id, quantity=quantity, unit_price=product.price, subtotal=subtotal))
                    total += subtotal
                order.total_amount = total
                db.session.commit()
                break
            except Exception:
                db.session.rollback()
                from sqlalchemy.exc import IntegrityError
                # A uniqueness conflict may be caused by concurrent allocation; retry.
                try:
                    raise
                except IntegrityError:
                    continue
                except Exception:
                    return None, "ثبت سفارش با خطا مواجه شد."
        else:
            return None, "ایجاد شماره سفارش همزمان ناموفق بود. لطفاً دوباره تلاش کنید."

        log_activity(administrator_id=administrator_id, action="create_order", category="order", description=f"Order created: {order.order_number}", entity_type="order", entity_id=order.id)
        return order, None

    @staticmethod
    def update_order(order: Order, data: dict, administrator_id: int = None, products=None) -> tuple:
        """Validate and update an order and reconcile stock atomically."""
        new_status = data.get("status", order.status)
        if new_status not in Order.STATUSES:
            return None, "وضعیت سفارش نامعتبر است."
        customer_name = data.get("customer_name", order.customer_name).strip()
        if not customer_name:
            return None, "نام مشتری الزامی است."

        submitted = data.get("products") if data.get("products") is not None else products
        if submitted is not None:
            validated, error = OrderService._validate_items(submitted)
            if error:
                return None, error
        else:
            validated = [(item.product, item.quantity) for item in order.items if item.product]

        old_status = order.status
        try:
            old_items = list(order.items.all())
            if old_status in OrderService.RESERVES_STOCK:
                for item in old_items:
                    if item.product:
                        OrderService._apply_stock_delta(order, item.product, item.quantity, administrator_id, f"بازگشت موقت موجودی برای ویرایش سفارش {order.order_number}")
            if new_status in OrderService.RESERVES_STOCK:
                for product, quantity in validated:
                    OrderService._apply_stock_delta(order, product, -quantity, administrator_id, f"رزرو موجودی برای سفارش ویرایش‌شده {order.order_number}")

            order.customer_name = customer_name
            order.customer_phone = data.get("customer_phone", order.customer_phone or "").strip() or None
            order.customer_address = data.get("customer_address", order.customer_address or "").strip() or None
            order.description = data.get("description", order.description or "").strip() or None
            order.status = new_status
            order.channel = data.get("channel", order.channel)

            if submitted is not None:
                OrderItem.query.filter_by(order_id=order.id).delete(synchronize_session=False)
                total = 0
                for product, quantity in validated:
                    subtotal = product.price * quantity
                    db.session.add(OrderItem(order_id=order.id, product_id=product.id, quantity=quantity, unit_price=product.price, subtotal=subtotal))
                    total += subtotal
                order.total_amount = total
            db.session.commit()
        except ValueError as exc:
            db.session.rollback()
            return None, str(exc)
        except Exception:
            db.session.rollback()
            return None, "به‌روزرسانی سفارش با خطا مواجه شد."

        log_activity(administrator_id=administrator_id, action="update_order", category="order", description=f"Order updated: {order.order_number}", entity_type="order", entity_id=order.id)
        return order, None

    @staticmethod
    def change_status(order: Order, new_status: str, administrator_id: int = None) -> tuple:
        """Change status and reconcile stock exactly once for each lifecycle transition."""
        if new_status not in Order.STATUSES:
            return None, "وضعیت نامعتبر است."
        old_status = order.status
        if old_status == new_status:
            return order, None
        try:
            old_reserved = old_status in OrderService.RESERVES_STOCK
            new_reserved = new_status in OrderService.RESERVES_STOCK
            if old_reserved and not new_reserved:
                for item in order.items:
                    if item.product:
                        OrderService._apply_stock_delta(order, item.product, item.quantity, administrator_id, f"لغو رزرو موجودی سفارش {order.order_number}")
            elif new_reserved and not old_reserved:
                for item in order.items:
                    if item.product:
                        OrderService._apply_stock_delta(order, item.product, -item.quantity, administrator_id, f"رزرو مجدد موجودی سفارش {order.order_number}")
            order.status = new_status
            db.session.commit()
        except ValueError as exc:
            db.session.rollback()
            return None, str(exc)
        except Exception:
            db.session.rollback()
            return None, "تغییر وضعیت سفارش با خطا مواجه شد."

        log_activity(administrator_id=administrator_id, action="change_order_status", category="order", description=f"Order {order.order_number} status changed from {old_status} to {new_status}", entity_type="order", entity_id=order.id)
        return order, None

    @staticmethod
    def delete_order(order: Order, administrator_id: int = None) -> bool:
        """Delete an order and restore stock if it had reserved stock."""
        order_number = order.order_number
        order_id = order.id
        try:
            if order.status in OrderService.RESERVES_STOCK:
                for item in order.items:
                    if item.product:
                        OrderService._apply_stock_delta(order, item.product, item.quantity, administrator_id, f"بازگرداندن موجودی پس از حذف سفارش {order_number}")
            db.session.delete(order)
            db.session.commit()
        except Exception:
            db.session.rollback()
            return False

        log_activity(administrator_id=administrator_id, action="delete_order", category="order", description=f"Order deleted: {order_number}", entity_type="order", entity_id=order_id)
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

        allowed_sort_fields = {"created_at", "updated_at", "order_number", "customer_name", "total_amount", "status"}
        if sort_by not in allowed_sort_fields:
            sort_by = "created_at"
        if sort_order not in {"asc", "desc"}:
            sort_order = "desc"
        sort_column = getattr(Order, sort_by)
        query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())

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