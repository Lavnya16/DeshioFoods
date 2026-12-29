from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.conf import settings
from accounts.models import User
from catalog.models import Product, Category


class AdminRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=150, required=True)
    invite_code = forms.CharField(
        label="Admin invitation code",
        widget=forms.PasswordInput,
        help_text="Ask the primary Deshio administrator for the invitation code."
    )

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def clean_invite_code(self):
        code = self.cleaned_data.get("invite_code", "")
        if not settings.ADMIN_INVITE_CODE or code != settings.ADMIN_INVITE_CODE:
            raise forms.ValidationError("Invalid or unavailable administrator invitation code.")
        return code

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.SUPERADMIN
        user.is_staff = True
        user.is_active = True
        if commit:
            user.save()
        return user


class AdminProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            "category", "name", "sku", "description", "image",
            "price", "compare_price", "stock", "is_active", "is_featured",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "price": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
            "compare_price": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
            "stock": forms.NumberInput(attrs={"min": "0", "step": "1"}),
        }

    def save(self, commit=True):
        product = super().save(commit=False)
        product.seller = None
        if commit:
            product.save()
            self.save_m2m()
        return product


class AdminCategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "description", "image", "is_active")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}
