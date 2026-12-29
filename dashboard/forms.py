
from django import forms
from django.forms import inlineformset_factory

from catalog.models import Product, ProductVariant, Category
from accounts.models import User
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm


# --------------------------------------------------
# ADMIN PRODUCT FORM
# --------------------------------------------------

class AdminProductForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = (
            "category",
            "name",
            "sku",
            "description",
            "image",
            "price",
            "compare_price",
            "stock",
            "is_active",
            "is_featured",
        )

        widgets = {
            "description": forms.Textarea(attrs={
                "rows": 4
            }),

            "price": forms.NumberInput(attrs={
                "min": "0",
                "step": "0.01"
            }),

            "compare_price": forms.NumberInput(attrs={
                "min": "0",
                "step": "0.01"
            }),

            "stock": forms.NumberInput(attrs={
                "min": "0"
            }),
        }

    def save(self, commit=True):
        product = super().save(commit=False)

        # Deshio Foods is centrally managed by Admin.
        product.seller = None

        if commit:
            product.save()
            self.save_m2m()

        return product


# --------------------------------------------------
# PRODUCT PACK SIZE / VARIANT FORM
# --------------------------------------------------

class ProductVariantForm(forms.ModelForm):

    class Meta:
        model = ProductVariant

        fields = (
            "pack_size",
            "weight_in_grams",
            "sku",
            "price",
            "compare_price",
            "stock",
            "is_active",
        )

        widgets = {
            "pack_size": forms.TextInput(attrs={
                "placeholder": "Example: 200 g, 1 kg, 5 kg"
            }),

            "weight_in_grams": forms.NumberInput(attrs={
                "min": "1",
                "placeholder": "Example: 200, 1000, 5000"
            }),

            "sku": forms.TextInput(attrs={
                "placeholder": "Unique pack SKU"
            }),

            "price": forms.NumberInput(attrs={
                "min": "0.01",
                "step": "0.01"
            }),

            "compare_price": forms.NumberInput(attrs={
                "min": "0.01",
                "step": "0.01"
            }),

            "stock": forms.NumberInput(attrs={
                "min": "0"
            }),
        }


# --------------------------------------------------
# PRODUCT VARIANT FORMSET
# --------------------------------------------------

ProductVariantFormSet = inlineformset_factory(
    Product,
    ProductVariant,
    form=ProductVariantForm,
    extra=1,
    can_delete=True,
)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "description", "image", "is_active")


class AdminRegistrationForm(UserCreationForm):
    invitation_code = forms.CharField(
        label="Administrator invitation code",
        widget=forms.PasswordInput,
        help_text="Ask the site owner for the private invitation code."
    )

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "phone")

    def clean_invitation_code(self):
        supplied = self.cleaned_data.get("invitation_code", "")
        expected = getattr(settings, "ADMIN_INVITE_CODE", "")
        if not expected or supplied != expected:
            raise forms.ValidationError("The invitation code is invalid.")
        return supplied

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.SUPERADMIN
        user.is_staff = True
        user.is_active = True
        if commit:
            user.save()
        return user
