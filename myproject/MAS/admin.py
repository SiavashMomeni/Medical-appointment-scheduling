from django.contrib import admin
from .models import User, Doctor, Schedule, Appointment, MedicalHistory, Specialization

admin.site.register(User)
admin.site.register(Doctor)
admin.site.register(Schedule)
admin.site.register(Appointment)
admin.site.register(MedicalHistory)
admin.site.register(Specialization)
# Register your models here.
