from django import forms
from django.contrib.auth.models import User
from .models import Event, Shift, Announcement
class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, min_length=8)
    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email"]
    def save(self, commit=True):
        user = super().save(commit=False); user.set_password(self.cleaned_data["password"])
        if commit: user.save()
        return user
class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "description", "location", "start_date", "end_date"]
        widgets = {"start_date": forms.DateInput(attrs={"type":"date"}), "end_date": forms.DateInput(attrs={"type":"date"})}
class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ["event", "title", "zone", "starts_at", "ends_at", "capacity"]
        widgets = {"starts_at": forms.DateTimeInput(attrs={"type":"datetime-local"}, format="%Y-%m-%dT%H:%M"),
                   "ends_at": forms.DateTimeInput(attrs={"type":"datetime-local"}, format="%Y-%m-%dT%H:%M")}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("starts_at", "ends_at"): self.fields[name].input_formats = ["%Y-%m-%dT%H:%M"]
class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "message", "event"]
