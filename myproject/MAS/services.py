# services/appointment_service.py
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ValidationError

class AppointmentService:
    @staticmethod
    def book_appointment(patient, doctor, requested_time):
        # Check if doctor is available at requested time
        available_slots = ScheduleService.get_available_slots(doctor, requested_time.date())
        
        if requested_time not in available_slots:
            raise ValidationError("Requested time is not available")
        
        # Check if patient already has an appointment at this time
        existing_appointments = Appointment.objects.filter(
            patient=patient,
            appointment_time__date=requested_time.date()
        )
        
        if existing_appointments.exists():
            raise ValidationError("You already have an appointment on this day")
        
        # Create appointment
        schedule = Schedule.objects.get(
            doctor=doctor,
            day_of_week=requested_time.weekday(),
            start_time__lte=requested_time.time(),
            end_time__gte=(requested_time + timedelta(minutes=doctor.schedule_set.first().duration_per_visit)).time()
        )
        
        appointment = Appointment.objects.create(
            patient=patient,
            doctor=doctor,
            schedule=schedule,
            appointment_time=requested_time,
            status='CONFIRMED'
        )
        
        # Send notification
        NotificationService.send_appointment_confirmation(patient, appointment)
        
        return appointment

# services/schedule_service.py
class ScheduleService:
    @staticmethod
    def get_available_slots(doctor, date):
        day_of_week = date.weekday()
        schedules = Schedule.objects.filter(doctor=doctor, day_of_week=day_of_week)
        
        available_slots = []
        
        for schedule in schedules:
            current_time = datetime.combine(date, schedule.start_time)
            end_time = datetime.combine(date, schedule.end_time)
            
            while current_time + timedelta(minutes=schedule.duration_per_visit) <= end_time:
                # Check if this slot is already booked
                conflicting_appointments = Appointment.objects.filter(
                    doctor=doctor,
                    appointment_time=current_time,
                    status__in=['CONFIRMED', 'PENDING']
                )
                
                if not conflicting_appointments.exists():
                    available_slots.append(current_time)
                
                current_time += timedelta(minutes=schedule.duration_per_visit)
        
        return available_slots