"""
Functionality 3 - Pet Accessories Shop
  * browse/search/filter products
  * session cart -> checkout creates an Order with EMBEDDED items
  * stock is reduced on checkout and restored on cancellation
  * staff manage products and order statuses
"""
from decimal import Decimal

from bson import ObjectId
from bson.errors import InvalidId
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.models import Address, OwnerProfile
from core.views import staff_required

from .forms import CheckoutForm, ProductForm, ShopFilterForm
from .models import Order, OrderItem, Product


def product_list(request):
    form = ShopFilterForm(request.GET or None)
    products = Product.objects.filter(is_active=True)
    if form.is_valid():
        q = form.cleaned_data.get("q")
        category = form.cleaned_data.get("category")
        max_price = form.cleaned_data.get("max_price")
        if q:
            products = products.filter(name__icontains=q)
        if category:
            products = products.filter(category=category)
        if max_price is not None:
            products = products.filter(price__lte=max_price)
    products = products.order_by("price")
    return render(request, "shop/product_list.html", {"products": products, "form": form})


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    return render(request, "shop/product_detail.html", {"product": product})


# ---------- Cart (kept in the session as {product_id: quantity}) ----------
def _cart(request):
    return request.session.setdefault("cart", {})


def _cart_lines(cart):
    lines, total = [], Decimal("0")
    ids = []
    for pid in cart:
        try:
            ids.append(ObjectId(pid))
        except InvalidId:
            pass
    for p in Product.objects.filter(pk__in=ids):
        qty = cart[str(p.pk)]
        line_total = p.price * qty
        total += line_total
        lines.append({"product": p, "quantity": qty, "line_total": line_total})
    return lines, total


@require_POST
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    cart = _cart(request)
    qty = cart.get(str(product.pk), 0) + max(1, int(request.POST.get("quantity", 1)))
    if qty > product.stock:
        messages.error(request, f"Sorry, only {product.stock} × {product.name} in stock.")
    else:
        cart[str(product.pk)] = qty
        request.session.modified = True
        messages.success(request, f"Added {product.name} to your cart.")
    return redirect(request.POST.get("next") or "cart")


@require_POST
def cart_update(request, pk):
    cart = _cart(request)
    qty = int(request.POST.get("quantity", 0))
    if qty <= 0:
        cart.pop(str(pk), None)
        messages.info(request, "Item removed from cart.")
    else:
        product = get_object_or_404(Product, pk=pk)
        cart[str(pk)] = min(qty, product.stock)
        if qty > product.stock:
            messages.warning(request, f"Only {product.stock} available - quantity adjusted.")
    request.session.modified = True
    return redirect("cart")


def cart_view(request):
    lines, total = _cart_lines(_cart(request))
    return render(request, "shop/cart.html", {"lines": lines, "total": total})


@login_required
def checkout(request):
    cart = _cart(request)
    lines, total = _cart_lines(cart)
    if not lines:
        messages.info(request, "Your cart is empty.")
        return redirect("product_list")
    profile = OwnerProfile.objects.filter(user=request.user).first()
    addr = profile.address if profile and profile.address else Address()
    form = CheckoutForm(request.POST or None, initial={
        "street": addr.street, "city": addr.city, "country": addr.country})
    if request.method == "POST" and form.is_valid():
        for line in lines:  # re-check stock right before placing the order
            if line["quantity"] > line["product"].stock:
                messages.error(request, f"Not enough stock for {line['product'].name}.")
                return redirect("cart")
        order = Order.objects.create(
            customer=request.user,
            items=[OrderItem(product_id=l["product"].pk, product_name=l["product"].name,
                             unit_price=l["product"].price, quantity=l["quantity"]) for l in lines],
            shipping_address=Address(**form.cleaned_data),
            total=total,
        )
        for line in lines:  # update many documents: decrease stock
            Product.objects.filter(pk=line["product"].pk).update(stock=F("stock") - line["quantity"])
        request.session["cart"] = {}
        messages.success(request, f"Thank you! Order #{order.short_id} has been placed.")
        return redirect("order_detail", pk=order.pk)
    return render(request, "shop/checkout.html", {"form": form, "lines": lines, "total": total})


@login_required
def order_list(request):
    return render(request, "shop/order_list.html",
                  {"orders": Order.objects.filter(customer=request.user)})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.customer != request.user and not request.user.is_staff:
        return redirect("order_list")
    return render(request, "shop/order_detail.html", {"order": order, "statuses": Order.STATUS_CHOICES})


def _restock(order):
    for item in order.items:
        Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)


@login_required
@require_POST
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk, customer=request.user)
    if order.status == "placed":
        order.status = "cancelled"
        order.save(update_fields=["status"])
        _restock(order)
        messages.warning(request, f"Order #{order.short_id} was cancelled.")
    else:
        messages.error(request, "This order is already being processed and cannot be cancelled.")
    return redirect("order_detail", pk=order.pk)


# ---------- Staff ----------
@staff_required
def staff_products(request):
    return render(request, "shop/staff_products.html", {"products": Product.objects.all()})


@staff_required
def product_edit(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else None
    form = ProductForm(request.POST or None, instance=product)
    if request.method == "POST" and form.is_valid():
        p = form.save()
        messages.success(request, f"Product '{p.name}' saved.")
        return redirect("staff_products")
    return render(request, "core/simple_form.html", {
        "form": form, "title": f"Edit {product.name}" if product else "New product",
        "cancel_url": "staff_products",
    })


@staff_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.delete()
        messages.warning(request, "Product deleted.")
        return redirect("staff_products")
    return render(request, "core/confirm_delete.html", {"object": product, "cancel_url": "staff_products"})


@staff_required
def staff_orders(request):
    status = request.GET.get("status", "")
    orders = Order.objects.select_related("customer")
    if status:
        orders = orders.filter(status=status)
    return render(request, "shop/staff_orders.html",
                  {"orders": orders, "status": status, "statuses": Order.STATUS_CHOICES})


@staff_required
@require_POST
def staff_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get("status")
    if new_status in dict(Order.STATUS_CHOICES) and new_status != order.status:
        if new_status == "cancelled" and order.status != "cancelled":
            _restock(order)
        order.status = new_status
        order.save(update_fields=["status"])
        messages.success(request, f"Order #{order.short_id} is now {order.get_status_display()}.")
    return redirect(request.POST.get("next") or "staff_orders")
