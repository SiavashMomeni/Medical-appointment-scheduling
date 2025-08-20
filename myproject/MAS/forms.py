from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Appointment, Schedule, Doctor

class UserRegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'phone_number', 'national_id', 'user_type', 'password1', 'password2'
        ]
        widgets = {
            'user_type': forms.Select(choices=User.USER_TYPES),
        }

class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['doctor', 'appointment_time']
        widgets = {
            'appointment_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)  # 👈 user رو برداریم
        super().__init__(*args, **kwargs)

        # محدود کردن انتخاب دکتر فقط برای کاربرهای patient
        if user and user.user_type == 'PATIENT':
            self.fields['doctor'].queryset = Doctor.objects.filter(is_verified=True)    

class ScheduleForm(forms.ModelForm):
    class Meta:
        model = Schedule
        fields = ['day_of_week', 'start_time', 'end_time', 'duration_per_visit']
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }

class DoctorVerificationForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = ['is_verified']