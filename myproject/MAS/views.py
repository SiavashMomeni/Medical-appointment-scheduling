from django.shortcuts import render, redirect
from django.views.generic import CreateView, ListView, UpdateView
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from .models import User, Appointment, Schedule, Doctor, MedicalHistory
from .forms import UserRegistrationForm, AppointmentForm, ScheduleForm, DoctorVerificationForm
from .services import AppointmentService

class CustomLoginView(LoginView):
    template_name = 'registration/login.html'
    redirect_authenticated_user = True
    def get_success_url(self):
        return reverse_lazy('MAS:dashboard_redirect')    

class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('MAS:home')

class UserRegistrationView(CreateView):
    form_class = UserRegistrationForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('MAS:login')

    def form_valid(self, form):
        response = super().form_valid(form)
        if form.instance.user_type == 'DOCTOR':
            Doctor.objects.create(user=form.instance)
        return response

class AppointmentCreateView(LoginRequiredMixin, CreateView):
    model = Appointment
    form_class = AppointmentForm
    template_name = 'appointments/book.html'
    success_url = reverse_lazy('MAS:appointment_list')
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        form.instance.patient = self.request.user
        try:
            appointment = AppointmentService.book_appointment(
                self.request.user,
                form.cleaned_data['doctor'],
                form.cleaned_data['appointment_time']
            )
            return super().form_valid(form)
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)

class AppointmentListView(LoginRequiredMixin, ListView):
    model = Appointment
    template_name = 'appointments/list.html'
    context_object_name = 'appointments'
    
    def get_queryset(self):
        if self.request.user.user_type == 'PATIENT':
            return Appointment.objects.filter(patient=self.request.user)
        elif self.request.user.user_type == 'DOCTOR':
            return Appointment.objects.filter(doctor=self.request.user.doctor)
        return Appointment.objects.none()

class DoctorDashboardView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = Appointment
    template_name = 'doctors/dashboard.html'
    context_object_name = 'appointments'
    
    def test_func(self):
        return self.request.user.user_type == 'DOCTOR'
    
    def get_queryset(self):
        today = timezone.now().date()
        return Appointment.objects.filter(
            doctor=self.request.user.doctor,
            appointment_time__date=today,
            status__in=['CONFIRMED', 'PENDING']
        ).order_by('appointment_time')

class ScheduleUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Schedule
    form_class = ScheduleForm
    template_name = 'doctors/schedule.html'
    success_url = reverse_lazy('MAS:doctor_dashboard')
    
    def test_func(self):
        return self.request.user.user_type == 'DOCTOR'
    
    def get_object(self):
        return self.request.user.doctor.schedule_set.first()

class PendingDoctorsListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = Doctor
    template_name = 'admin/verify_doctor.html'
    context_object_name = 'doctors'
    
    def test_func(self):
        return self.request.user.user_type == 'ADMIN'
    
    def get_queryset(self):
        return Doctor.objects.filter(is_verified=False)

class DoctorVerificationView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Doctor
    form_class = DoctorVerificationForm
    template_name = 'admin/verify_doctor_detail.html'
    success_url = reverse_lazy('pending_doctors')
    
    def test_func(self):
        return self.request.user.user_type == 'ADMIN'

class MedicalHistoryListView(LoginRequiredMixin, ListView):
    model = MedicalHistory
    template_name = 'medical_history/history.html'
    context_object_name = 'histories'
    
    def get_queryset(self):
        if self.request.user.user_type == 'PATIENT':
            return MedicalHistory.objects.filter(appointment__patient=self.request.user)
        elif self.request.user.user_type == 'DOCTOR':
            return MedicalHistory.objects.filter(appointment__doctor=self.request.user.doctor)
        return MedicalHistory.objects.none()

def home(request):
    return render(request, 'home.html')


def dashboard_redirect(request):
    if request.user.user_type == 'DOCTOR':
        return redirect('MAS:doctor_dashboard')
    elif request.user.user_type == 'ADMIN':
        return redirect('MAS:admin_dashboard')
    else:  # PATIENT
        return redirect('MAS:patient_dashboard')

def admin_dashboard(request):
    if request.user.user_type != 'ADMIN':
        raise PermissionDenied
    pending_doctors = Doctor.objects.filter(is_verified=False)
    return render(request, 'admin/dashboard.html', {'pending_doctors': pending_doctors})


def doctor_dashboard(request):
    if request.user.user_type != 'DOCTOR':
        raise PermissionDenied
    appointments = Appointment.objects.filter(doctor=request.user.doctor)
    return render(request, 'doctor/dashboard.html', {'appointments': appointments})


def patient_dashboard(request):
    if request.user.user_type != 'PATIENT':
        raise PermissionDenied
    appointments = Appointment.objects.filter(patient=request.user)
    return render(request, 'appointments/list.html', {'appointments': appointments})