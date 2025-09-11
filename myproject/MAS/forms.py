from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Appointment, Schedule, Doctor, Specialization
from .services import ScheduleService
import datetime

class UserRegistrationForm(UserCreationForm):
    license_number = forms.CharField(
        max_length=50,
        label="شماره نظام پزشکی",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    specializations = forms.ModelMultipleChoiceField(
        queryset=Specialization.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        label="تخصص‌ها",
        required=False
    )

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'phone_number', 'national_id', 'user_type',
            'password1', 'password2',
            'license_number', 'specializations'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'national_id': forms.TextInput(attrs={'class': 'form-control'}),
            'user_type': forms.Select(attrs={'class': 'form-select'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'password2': forms.PasswordInput(attrs={'class': 'form-control'}),
        }

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'phone_number', 'national_id', 'user_type',
            'password1', 'password2',
            'license_number', 'specializations'   # 👈 اضافه شدند
        ]
        widgets = {
            'user_type': forms.Select(choices=User.USER_TYPES),
        }

    def save(self, commit=True):
        user = super().save(commit=False)

        if commit:
            user.save()

            # اگر دکتر بود، رکورد Doctor بسازیم
            if user.user_type == 'DOCTOR':
                doctor = Doctor.objects.create(
                    user=user,
                    license_number=self.cleaned_data.get('license_number', ''),
                    is_verified=False
                )
                doctor.specializations.set(self.cleaned_data.get('specializations', []))

        return user
class AppointmentForm(forms.ModelForm):
    appointment_date = forms.DateField(
        label="تاریخ نوبت",
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    appointment_time = forms.ChoiceField(
        label="زمان‌های موجود",
        required=False,
        choices=[],
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Appointment
        fields = ['doctor', 'appointment_date', 'appointment_time']
        widgets = {
            'doctor': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if user and user.user_type == 'PATIENT':
            self.fields['doctor'].queryset = Doctor.objects.filter(is_verified=True)

        # اگر فرم قبلاً ارسال شده و تاریخ و پزشک انتخاب شده
        if self.data.get('doctor') and self.data.get('appointment_date'):
            try:
                doctor_id = int(self.data.get('doctor'))
                appointment_date_str = self.data.get('appointment_date')
                doctor = Doctor.objects.get(pk=doctor_id)
                
                from .services import ScheduleService
                from datetime import datetime
                appointment_date = datetime.strptime(appointment_date_str, '%Y-%m-%d').date()
                
                # استفاده از سرویس به‌روز شده که زمان‌های رزرو شده را فیلتر می‌کند
                slots = ScheduleService.get_available_slots(doctor, appointment_date)
                time_choices = [(s.strftime("%Y-%m-%d %H:%M"), s.strftime("%H:%M")) for s in slots]
                self.fields['appointment_time'].choices = time_choices
                
            except (ValueError, Doctor.DoesNotExist):
                self.fields['appointment_time'].choices = []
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