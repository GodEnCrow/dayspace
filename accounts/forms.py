from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile

from .models import validate_birth_date


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(
        label="Имя",
        max_length=150,
        required=True,
    )

    birth_date = forms.DateField(
        label="Дата рождения",
        widget=forms.DateInput(
            attrs={"type": "date"},
            format="%Y-%m-%d",
        ),
        input_formats=["%Y-%m-%d"],
        validators=[validate_birth_date],
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "birth_date",
            "password1",
            "password2",
        )

class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(
        label="Имя",
        max_length=150,
        required=True,
    )

    class Meta:
        model = Profile

        fields = [
            "first_name",
            "birth_date",
            "interests",
        ]

        widgets = {
            "birth_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d",
            ),
            "interests": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["first_name"].initial = user.first_name