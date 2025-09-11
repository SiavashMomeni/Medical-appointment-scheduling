# services/appointment_service.py
from django.utils import timezone
from datetime import datetime, timedelta
from django.core.exceptions import ValidationError
from .models import Schedule, Appointment


class AppointmentService:
    @staticmethod
    def book_appointment(patient, doctor, requested_time):
        # پیدا کردن روز هفته از تاریخ درخواستی
        day_of_week = requested_time.strftime('%w')  # '0' یکشنبه، '1' دوشنبه، ..., '6' شنبه
        
        # پیدا کردن برنامه زمانی پزشک برای روز مورد نظر
        schedules = Schedule.objects.filter(
            doctor=doctor,
            day_of_week=day_of_week
        )
        
        if not schedules.exists():
            raise ValidationError("پزشک مورد نظر در این روز برنامه‌ای ندارد.")
        
        # پیدا کردن برنامه زمانی مناسب برای زمان درخواستی
        schedule = None
        for s in schedules:
            if (s.start_time <= requested_time.time() and 
                s.end_time >= (requested_time + timedelta(minutes=s.duration_per_visit)).time()):
                schedule = s
                break
        
        if not schedule:
            raise ValidationError("زمان انتخاب شده خارج از برنامه زمانی پزشک است.")
        
        # بررسی اینکه آیا زمان انتخاب شده قبلاً رزرو شده است
        conflicting_appointments = Appointment.objects.filter(
            doctor=doctor,
            appointment_time=requested_time,
            status__in=['pending', 'confirmed']
        )
        
        if conflicting_appointments.exists():
            raise ValidationError("این زمان قبلاً رزرو شده است. لطفاً زمان دیگری انتخاب کنید.")
        
        # ایجاد نوبت جدید با اختصاص schedule
        appointment = Appointment(
            patient=patient,
            doctor=doctor,
            appointment_time=requested_time,
            schedule=schedule,  # این خط اضافه شده
            status='pending'
        )
        appointment.save()
        
        return appointment

# services/schedule_service.py
class ScheduleService:
    @staticmethod
    def get_available_slots(doctor, date):
        """
        دریافت زمان‌های خالی پزشک در تاریخ مشخص
        """
        # دریافت برنامه زمانی پزشک در آن تاریخ
        schedules = Schedule.objects.filter(
            doctor=doctor,
            day_of_week=date.strftime('%w')  # یا منطق مشابه برای تطبیق روز
        )
        
        # دریافت نوبت‌های رزرو شده در آن تاریخ
        appointments = Appointment.objects.filter(
            doctor=doctor,
            appointment_time__date=date,
            status__in=['pending', 'confirmed']
        )
        
        # تولید زمان‌های ممکن و فیلتر کردن زمان‌های occupied
        available_slots = []
        for schedule in schedules:
            # استفاده از datetime که import شده
            current_time = datetime.combine(date, schedule.start_time)
            end_time = datetime.combine(date, schedule.end_time)
            
            
            while current_time < end_time:
                # چک کردن آیا این زمان قبلاً رزرو شده
                is_occupied = any(
                    apt.appointment_time.time() == current_time.time()
                    for apt in appointments
                )
                
                if not is_occupied:
                    available_slots.append(current_time)
                
                current_time += timedelta(minutes=schedule.duration_per_visit)
        
        return available_slots