from django import forms

from core.forms import BootstrapMixin

from .models import Product


class ProductForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "category", "description", "price", "stock", "image_url", "tags", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}
        help_texts = {"tags": "Separate with commas, e.g. dog, small, rubber"}


class CheckoutForm(BootstrapMixin, forms.Form):
    street = forms.CharField(max_length=200)
    city = forms.CharField(max_length=100)
    country = forms.CharField(max_length=100, initial="Bahrain")


class ShopFilterForm(BootstrapMixin, forms.Form):
    q = forms.CharField(required=False, label="Search")
    category = forms.ChoiceField(
        required=False, choices=[("", "All categories")] + Product.CATEGORY_CHOICES
    )
    max_price = forms.DecimalField(required=False, min_value=0, label="Max price (BHD)")
