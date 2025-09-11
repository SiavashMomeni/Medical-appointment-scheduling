from django.urls import path
from . import views

app_name = 'MAS'

urlpatterns  = [
    path('', views.home, name='home'),
    path('register/', views.UserRegistrationView.as_view(), name='register'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    
    # بیماران
    path('appointments/book/', views.AppointmentCreateView.as_view(), name='book_appointment'),
    path('appointments/', views.AppointmentListView.as_view(), name='appointment_list'),
    path('appointment/<int:pk>/complete/', views.complete_appointment, name='complete_appointment'),
    path('appointment/<int:pk>/cancel/', views.cancel_appointment, name='cancel_appointment'),
    path('appointment/<int:pk>/detail/', views.appointment_detail, name='appointment_detail'),
    path('appointment/<int:pk>/result/', views.save_appointment_result, name='save_appointment_result'),
    path('patient/appointment/<int:pk>/', views.patient_appointment_detail, name='patient_appointment_detail'),
    
    # پزشکان
    path('doctor/schedule/', views.ScheduleListCreateView.as_view(), name='set_schedule'),
    path('schedule/<int:pk>/edit/', views.ScheduleUpdateView.as_view(), name='edit_schedule'),
    path('schedule/<int:pk>/delete/', views.ScheduleDeleteView.as_view(), name='delete_schedule'),
    
    # مدیر سیستم
    path('admin/doctors/', views.PendingDoctorsListView.as_view(), name='pending_doctors'),
    path('admin/doctors/<int:pk>/verify/', views.DoctorVerificationView.as_view(), name='verify_doctor_detail'),
    
    # تاریخچه ویزیت
    path('medical-history/', views.MedicalHistoryListView.as_view(), name='medical_history'),
    #dashboard_redirect

    path('dashboard/redirect/', views.dashboard_redirect, name='dashboard_redirect'),

    path('doctor/dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('patient/dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
]