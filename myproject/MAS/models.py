# models.py
from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission, BaseUserManager

class CustomUserManager(BaseUserManager):
    def create_user(self, username, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email must be set')
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(username, email, password, **extra_fields)

class User(AbstractUser):
    USER_TYPES = (
        ('PATIENT', 'Patient'),
        ('DOCTOR', 'Doctor'),
        ('ADMIN', 'Admin'),
    )
    
    user_type = models.CharField(max_length=10, choices=USER_TYPES)
    phone_number = models.CharField(max_length=15)
    national_id = models.CharField(max_length=10, unique=True)
    profile_picture = models.ImageField(upload_to='profiles/', null=True, blank=True)
    
    # حل مشکل groups و user_permissions
    groups = models.ManyToManyField(
        Group,
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name="custom_user_set",
        related_query_name="custom_user",
    )
    
    user_permissions = models.ManyToManyField(
        Permission,
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name="custom_user_set",
        related_query_name="custom_user",
    )

    def __str__(self):
        return self.username

class Specialization(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    def __str__(self):
        return self.name   #

class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    specializations = models.ManyToManyField(Specialization)
    license_number = models.CharField(max_length=50)
    is_verified = models.BooleanField(default=False)
    def __str__(self):
        return f"دکتر {self.user.get_full_name()} - {self.license_number}"  
      

class Schedule(models.Model):
    MONDAY = 1
    TUESDAY = 2
    WEDNESDAY = 3
    THURSDAY = 4
    FRIDAY = 5
    SATURDAY = 6
    SUNDAY = 0
    
    DAYS_OF_WEEK = [
        (MONDAY, 'دوشنبه'),
        (TUESDAY, 'سه شنبه'),
        (WEDNESDAY, 'چهارشنبه'),
        (THURSDAY, 'پنجشنبه'),
        (FRIDAY, 'جمعه'),
        (SATURDAY, 'شنبه'),
        (SUNDAY, 'یکشنبه'),
    ]
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)
    day_of_week = models.PositiveSmallIntegerField()  # 0=Sunday, 1=Monday, etc.
    start_time = models.TimeField()
    end_time = models.TimeField()
    duration_per_visit = models.PositiveSmallIntegerField(default=30)
    def __str__(self):
        return f"{self.get_day_of_week_display()} - {self.start_time} تا {self.end_time}"  # in minutes

class Appointment(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('CANCELED', 'Canceled'),
        ('COMPLETED', 'Completed'),
    )
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='patient_appointments')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='doctor_appointments')
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE)
    appointment_time = models.DateTimeField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
        # اضافه کردن فیلد result    
    result = models.TextField(blank=True, null=True, verbose_name='نتایج ویزیت')
    

class MedicalHistory(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE)
    diagnosis = models.TextField()
    prescription = models.TextField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)