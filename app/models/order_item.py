"""Order Item model for multi-product orders."""
from datetime import datetime, timezone
from app.extensions import db


class OrderItem(db.Model):
    """Represents a product item within an order."""

    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id = db.Column(
        db.Integer, db.ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True
    )
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.BigInteger, nullable=False)  # Snapshot of price at order time
    subtotal = db.Column(db.BigInteger, nullable=False)  # quantity * unit_price

    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships using back_populates
    order = db.relationship("Order", back_populates="items", lazy="select")
    product = db.relationship("Product", back_populates="order_items", lazy="select")

    # Order item statuses
    def __repr__(self):
        return f"<OrderItem {self.id} - Order {self.order_id} x {self.quantity}>"