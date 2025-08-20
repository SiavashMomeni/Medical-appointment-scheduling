# tests/test_appointment_services.py
from django.test import TestCase
from django.utils import timezone
from users.models import User
from doctors.models import Doctor, Specialization, Schedule
from services.appointment_service import AppointmentService

class AppointmentServiceTest(TestCase):
    def setUp(self):
        self.specialization = Specialization.objects.create(name='Cardiology')
        self.doctor_user = User.objects.create_user(
            username='doctor1',
            password='testpass',
            user_type='DOCTOR'
        )
        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            license_number='MD12345'
        )
        self.doctor.specializations.add(self.specialization)
        
        # Create schedule for Monday (weekday=0)
        self.schedule = Schedule.objects.create(
            doctor=self.doctor,
            day_of_week=0,
            start_time='09:00',
            end_time='17:00',
            duration_per_visit=30
        )
        
        self.patient = User.objects.create_user(
            username='patient1',
            password='testpass',
            user_type='PATIENT'
        )
    
    def test_book_appointment(self):
        appointment_time = timezone.make_aware(timezone.datetime(2023, 6, 5, 10, 0))  # Monday
        appointment = AppointmentService.book_appointment(
            self.patient,
            self.doctor,
            appointment_time
        )
        self.assertEqual(appointment.status, 'CONFIRMED')