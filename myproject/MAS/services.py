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
        دریافت زمان‌های خالی پزشک در تاریخ مشخص با در نظر گرفتن نوبت‌های رزرو شده
        """
        # دریافت برنامه زمانی پزشک در آن تاریخ
        day_of_week = date.strftime('%w')  # '0' یکشنبه، '1' دوشنبه، ..., '6' شنبه
        schedules = Schedule.objects.filter(
            doctor=doctor,
            day_of_week=day_of_week
        )
        
        if not schedules.exists():
            return []
        
        # دریافت نوبت‌های رزرو شده در آن تاریخ
        start_of_day = timezone.make_aware(datetime.combine(date, datetime.min.time()))
        end_of_day = timezone.make_aware(datetime.combine(date, datetime.max.time()))
        
        booked_appointments = Appointment.objects.filter(
            doctor=doctor,
            appointment_time__range=(start_of_day, end_of_day),
            status__in=['pending', 'confirmed']
        )
        
        # تبدیل نوبت‌های رزرو شده به لیست زمان‌ها برای بررسی راحت‌تر
        booked_times = [apt.appointment_time for apt in booked_appointments]
        
        # تولید زمان‌های ممکن و فیلتر کردن زمان‌های occupied
        available_slots = []
        for schedule in schedules:
            current_time = timezone.make_aware(datetime.combine(date, schedule.start_time))
            end_time = timezone.make_aware(datetime.combine(date, schedule.end_time))
            
            while current_time + timedelta(minutes=schedule.duration_per_visit) <= end_time:
                # چک کردن آیا این زمان قبلاً رزرو شده
                is_booked = any(
                    abs((booked_time - current_time).total_seconds()) < 60  # اختلاف کمتر از 1 دقیقه
                    for booked_time in booked_times
                )
                
                if not is_booked:
                    available_slots.append(current_time)
                
                current_time += timedelta(minutes=schedule.duration_per_visit)
        
        return available_slots