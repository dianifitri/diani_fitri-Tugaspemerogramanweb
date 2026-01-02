from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User

from .models import Menu, Order


class RegisterForm(forms.ModelForm):
    password1 = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['username', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        base_input = (
            'w-full rounded-xl border border-gray-300 bg-white px-4 py-3 '
            'text-gray-900 placeholder-gray-400 shadow-sm '
            'focus:border-orange-500 focus:ring-2 focus:ring-orange-200'
        )
        self.fields['username'].widget.attrs.update({'class': base_input, 'placeholder': 'Username'})
        self.fields['email'].widget.attrs.update({'class': base_input, 'placeholder': 'Email'})
        self.fields['password1'].widget.attrs.update({'class': base_input, 'placeholder': 'Password'})
        self.fields['password2'].widget.attrs.update({'class': base_input, 'placeholder': 'Confirm password'})

    def clean(self):
        cleaned = super().clean()
        username = cleaned.get('username')
        email = cleaned.get('email')
        if username and User.objects.filter(username=username).exists():
            self.add_error('username', 'Username sudah digunakan')
        if email and User.objects.filter(email=email).exists():
            self.add_error('email', 'Email sudah digunakan')
        if cleaned.get('password1') != cleaned.get('password2'):
            raise forms.ValidationError("Password tidak sama")
        return cleaned

class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Username",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Masukkan username'
        })
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Masukkan password'
        })
    )


class MenuForm(forms.ModelForm):
    class Meta:
        model = Menu
        fields = ['category', 'name', 'price', 'description', 'image', 'is_available']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        base_input = (
            'w-full rounded-xl border border-gray-300 bg-white px-4 py-3 '
            'text-gray-900 placeholder-gray-400 shadow-sm '
            'focus:border-orange-500 focus:ring-2 focus:ring-orange-200'
        )
        base_select = (
            'w-full rounded-xl border border-gray-300 bg-white px-4 py-3 '
            'text-gray-900 shadow-sm '
            'focus:border-orange-500 focus:ring-2 focus:ring-orange-200'
        )
        self.fields['category'].widget.attrs.update({'class': base_select})
        self.fields['name'].widget.attrs.update({'class': base_input, 'placeholder': 'Nama menu'})
        self.fields['price'].widget.attrs.update({'class': base_input, 'placeholder': 'Harga'})
        self.fields['description'].widget.attrs.update({'class': base_input, 'placeholder': 'Deskripsi'})
        self.fields['image'].widget.attrs.update({'class': base_select})
        self.fields['is_available'].widget.attrs.update({'class': 'h-5 w-5 rounded border-gray-300 text-orange-600 focus:ring-orange-200'})


class CheckoutForm(forms.Form):
    payment_method = forms.ChoiceField(
        choices=[
            ('cod', 'Cash On Delivery'),
            ('transfer', 'Transfer Bank'),
            ('dummy', 'Dummy Gateway'),
        ],
        widget=forms.RadioSelect
    )


class UpdateOrderStatusForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['status']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance = getattr(self, 'instance', None)
        if not instance or not instance.pk:
            return

        if instance.status == 'pending':
            allowed = [('pending', 'Pending'), ('diproses', 'Diproses')]
        elif instance.status == 'diproses':
            allowed = [('diproses', 'Diproses'), ('selesai', 'Selesai')]
        else:
            allowed = [('selesai', 'Selesai')]

        self.fields['status'].choices = allowed
