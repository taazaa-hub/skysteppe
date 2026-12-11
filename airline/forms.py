from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Booking, ContactMessage


class BootstrapMixin:
    """Бүх талбарт Bootstrap-ийн class автоматаар нэмнэ."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
            field.widget.attrs.setdefault('class', css)


class ContactForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Таны нэр'}),
            'email': forms.EmailInput(attrs={'placeholder': 'И-мэйл хаяг'}),
            'message': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Асуултаа энд бичээрэй...'}),
        }

    def clean_message(self):
        message = self.cleaned_data['message'].strip()
        if len(message) < 10:
            raise forms.ValidationError('Зурвас хамгийн багадаа 10 тэмдэгт байна.')
        return message


class BookingForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['flight', 'full_name', 'phone', 'travel_date', 'passengers', 'seat_class', 'note']
        widgets = {
            'travel_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'note': forms.Textarea(attrs={'rows': 3}),
            'phone': forms.TextInput(attrs={'placeholder': '99112233'}),
        }

    def clean_travel_date(self):
        date = self.cleaned_data['travel_date']
        if date < timezone.localdate():
            raise forms.ValidationError('Өнгөрсөн огноогоор захиалга хийх боломжгүй.')
        return date

    def clean_phone(self):
        phone = self.cleaned_data['phone'].replace(' ', '').replace('-', '')
        digits = phone.lstrip('+')
        if not digits.isdigit() or len(digits) < 8:
            raise forms.ValidationError('Утасны дугаар дор хаяж 8 оронтой тоо байна.')
        return phone

    def clean_passengers(self):
        count = self.cleaned_data['passengers']
        if not 1 <= count <= 9:
            raise forms.ValidationError('Нэг захиалгад 1-9 зорчигч байна.')
        return count


class SignUpForm(BootstrapMixin, UserCreationForm):
    email = forms.EmailField(label='И-мэйл', required=True)

    class Meta:
        model = User
        fields = ['username', 'email']


class ChatForm(forms.Form):
    question = forms.CharField(max_length=1000, strip=True)
