# tests/test_appointment_views.py
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

class AppointmentViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        # Setup similar to above...
    
    def test_book_appointment_view(self):
        self.client.login(username='patient1', password='testpass')
        response = self.client.post(reverse('appointments:book'), {
            'doctor': self.doctor.id,
            'appointment_time': '2023-06-05 10:00:00'
        })
        self.assertEqual(response.status_code, 302)  # Redirect on success
        self.assertTrue(Appointment.objects.exists())