from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Availability, Doctor, Specialization, User


class PatientSignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50, required=False)
    email = forms.EmailField()
    phone = forms.CharField(max_length=20, required=False)

    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "email", "phone"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PATIENT
        if commit:
            user.save()
        return user


class AvailabilityForm(forms.ModelForm):
    class Meta:
        model = Availability
        fields = ["weekday", "start_time", "end_time", "slot_minutes"]
        widgets = {
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def clean(self):
        data = super().clean()
        if data.get("start_time") and data.get("end_time") and data["start_time"] >= data["end_time"]:
            raise forms.ValidationError("End time must be after start time.")
        return data


class DoctorCreateForm(forms.Form):
    """Used by admins to add a doctor (creates the login + profile together)."""
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50, required=False)
    username = forms.CharField(max_length=150)
    email = forms.EmailField(required=False)
    password = forms.CharField(widget=forms.PasswordInput, min_length=8)
    specialization = forms.ModelChoiceField(queryset=Specialization.objects.all())
    qualification = forms.CharField(max_length=120, required=False)
    experience_years = forms.IntegerField(min_value=0, initial=0)
    fee = forms.IntegerField(min_value=0, initial=500, label="Fee (₹)")
    bio = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def save(self):
        d = self.cleaned_data
        user = User.objects.create_user(
            username=d["username"], password=d["password"], email=d["email"],
            first_name=d["first_name"], last_name=d["last_name"], role=User.Role.DOCTOR,
        )
        return Doctor.objects.create(
            user=user, specialization=d["specialization"], qualification=d["qualification"],
            experience_years=d["experience_years"], fee=d["fee"], bio=d["bio"],
        )


class DoctorProfileForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = ["specialization", "qualification", "experience_years", "fee", "bio"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 3})}


class SpecializationForm(forms.ModelForm):
    class Meta:
        model = Specialization
        fields = ["name"]
