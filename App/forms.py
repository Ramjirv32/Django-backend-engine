from django import forms

class SignupForm(forms.Form):
    name = forms.CharField(max_length=100)
    username = forms.CharField(max_length=100)
    email = forms.EmailField()
    phone = forms.CharField(max_length=20)
    city = forms.CharField(max_length=50)
    country = forms.CharField(max_length=50)
    dob = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}),
        required=True
    )
    password = forms.CharField(widget=forms.PasswordInput())
    confirm_password = forms.CharField(widget=forms.PasswordInput())


class LoginForm(forms.Form):
    username = forms.CharField(max_length=100)
    password = forms.CharField(widget=forms.PasswordInput())
