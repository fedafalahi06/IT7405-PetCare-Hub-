"""
Pet accessories shop models.

    Product  - its own collection (referenced by orders via product_id)
    Order    - the order's line items are EMBEDDED inside the order document
               (one-to-many embedded). Each item keeps a snapshot of the
               product name and price at the moment of purchase, so later
               price changes do not change old orders.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django_mongodb_backend.fields import (
    ArrayField,
    EmbeddedModelArrayField,
    EmbeddedModelField,
    ObjectIdField,
)
from django_mongodb_backend.models import EmbeddedModel

from core.models import Address


class Product(models.Model):
    CATEGORY_CHOICES = [
        ("food", "Food & Treats"),
        ("toys", "Toys"),
        ("beds", "Beds & Furniture"),
        ("collars", "Collars & Leashes"),
        ("health", "Health & Hygiene"),
    ]

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES)
    description = models.TextField()
    price = models.DecimalField(max_digits=7, decimal_places=3)
    stock = models.PositiveIntegerField(default=0)
    image_url = models.URLField(blank=True)
    tags = ArrayField(models.CharField(max_length=30), blank=True, default=list)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "products"
        ordering = ["name"]
        # Supports the shop's filter: find({category: X, price: {$lte: Y}}).sort({price: 1})
        indexes = [
            models.Index(fields=["category", "price"], name="product_cat_price_idx"),
        ]

    def __str__(self):
        return self.name


class OrderItem(EmbeddedModel):
    """Embedded inside Order.items - NOT a separate collection."""

    product_id = ObjectIdField()
    product_name = models.CharField(max_length=100)
    unit_price = models.DecimalField(max_digits=7, decimal_places=3)
    quantity = models.PositiveIntegerField()

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class Order(models.Model):
    STATUS_CHOICES = [
        ("placed", "Placed"),
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders"
    )
    items = EmbeddedModelArrayField(OrderItem)
    shipping_address = EmbeddedModelField(Address)
    total = models.DecimalField(max_digits=9, decimal_places=3, default=Decimal("0"))
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="placed")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "orders"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order {str(self.pk)[-6:].upper()} - {self.customer.username}"

    @property
    def short_id(self):
        return str(self.pk)[-6:].upper()
