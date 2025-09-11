from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Appointment, Schedule, Doctor
from .services import ScheduleService
import datetime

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
    appointment_date = forms.DateField(
        label="تاریخ نوبت",
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    appointment_time = forms.ChoiceField(
        label="زمان‌های موجود",
        required=False,
        choices=[]
    )

    class Meta:
        model = Appointment
        fields = ['doctor', 'appointment_date', 'appointment_time']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if user and user.user_type == 'PATIENT':
            self.fields['doctor'].queryset = Doctor.objects.filter(is_verified=True)

        # اگر فرم قبلاً ارسال شده و تاریخ و پزشک انتخاب شده
        if self.data.get('doctor') and self.data.get('appointment_date'):
            try:
                doctor_id = int(self.data.get('doctor'))
                appointment_date = self.data.get('appointment_date')
                doctor = Doctor.objects.get(pk=doctor_id)
                
                from .services import ScheduleService
                from datetime import datetime
                date_obj = datetime.strptime(appointment_date, '%Y-%m-%d').date()
                
                slots = ScheduleService.get_available_slots(doctor, date_obj)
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