from django.shortcuts import render, redirect, get_object_or_404
from django.utils.dateparse import parse_datetime
from django.views.generic import CreateView, ListView, UpdateView
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views import View
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.utils.dateparse import parse_datetime
from django.core.exceptions import ValidationError
from django.http import HttpResponseRedirect
from .models import User, Appointment, Schedule, Doctor, MedicalHistory
from .forms import UserRegistrationForm, AppointmentForm, ScheduleForm, DoctorVerificationForm
from .services import AppointmentService
from django.db.models import Q
from datetime import datetime, timedelta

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
    def get_success_url(self):
        return reverse_lazy('MAS:login')   
    

    # def form_valid(self, form):
    #     response = super().form_valid(form)
    #     if form.instance.user_type == 'DOCTOR':
    #         Doctor.objects.create(user=form.instance)
    #     return response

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
        # اگر کاربر فقط تاریخ و پزشک را انتخاب کرده و زمان را انتخاب نکرده
        if not form.cleaned_data.get('appointment_time'):
            form.add_error('appointment_time', 'لطفاً یک زمان انتخاب کنید')
            return self.form_invalid(form)
        
        from django.utils.dateparse import parse_datetime
        requested_time = parse_datetime(form.cleaned_data['appointment_time'])

        try:
            # استفاده از سرویس برای ایجاد نوبت
            appointment = AppointmentService.book_appointment(
                self.request.user,
                form.cleaned_data['doctor'],
                requested_time
            )
            # تنظیم object برای CreateView
            self.object = appointment
            return HttpResponseRedirect(self.get_success_url())
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)
    
    # جلوگیری از ذخیره خودکار فرم (چون ما خودمان نوبت را ایجاد می‌کنیم)
    def form_save(self, form, commit=True):
        return None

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
class AppointmentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Appointment
    fields = ['status', 'notes']
    template_name = 'appointments/manage.html'
    success_url = reverse_lazy('MAS:doctor_dashboard')

    def test_func(self):
        return self.request.user.user_type == 'DOCTOR'

    def get_queryset(self):
        return Appointment.objects.filter(doctor=self.request.user.doctor)    
    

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

class ScheduleListCreateView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'doctors/schedule.html'
    success_url = reverse_lazy('MAS:set_schedule')

    def test_func(self):
        return self.request.user.user_type == 'DOCTOR'

    def get(self, request, *args, **kwargs):
        schedules = Schedule.objects.filter(doctor=request.user.doctor)
        form = ScheduleForm()
        return render(request, self.template_name, {
            'schedules': schedules,
            'form': form
        })

    def post(self, request, *args, **kwargs):
        form = ScheduleForm(request.POST)
        if form.is_valid():
            schedule = form.save(commit=False)
            schedule.doctor = request.user.doctor
            schedule.save()
            return redirect(self.success_url)
        
        schedules = Schedule.objects.filter(doctor=request.user.doctor)
        return render(request, self.template_name, {
            'schedules': schedules,
            'form': form
        })
from django.views.generic import UpdateView, DeleteView
from django.urls import reverse_lazy
from .models import Schedule

class ScheduleUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Schedule
    form_class = ScheduleForm
    template_name = 'doctors/schedule_form.html'
    success_url = reverse_lazy('MAS:set_schedule')
    
    def test_func(self):
        schedule = self.get_object()
        return self.request.user.user_type == 'DOCTOR' and schedule.doctor.user == self.request.user

class ScheduleDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Schedule
    template_name = 'doctors/schedule_confirm_delete.html'
    success_url = reverse_lazy('MAS:set_schedule')
    
    def test_func(self):
        schedule = self.get_object()
        return self.request.user.user_type == 'DOCTOR' and schedule.doctor.user == self.request.user
    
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
    success_url = reverse_lazy('MAS:pending_doctors')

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
    # تعیین تاریخ پیش‌فرض (امروز)
    selected_date = request.GET.get('date', timezone.now().date().isoformat())
    
    try:
        selected_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
    except ValueError:
        selected_date = timezone.now().date()
    
    # محاسبه تاریخ قبلی و بعدی
    prev_date = (selected_date - timedelta(days=1)).isoformat()
    next_date = (selected_date + timedelta(days=1)).isoformat()
    
    # فیلتر کردن نوبت‌ها بر اساس تاریخ انتخاب شده
    appointments = Appointment.objects.filter(
        doctor=request.user.doctor,
        appointment_time__date=selected_date
    ).order_by('appointment_time')
    
    context = {
        'appointments': appointments,
        'selected_date': selected_date.isoformat(),
        'prev_date': prev_date,
        'next_date': next_date,
    }
    
    return render(request, 'doctors/dashboard.html', context)

@login_required
def patient_dashboard(request):
    # دریافت نوبت‌های بیمار
    appointments = Appointment.objects.filter(
        patient=request.user
    ).order_by('-appointment_time')
    
    return render(request, 'appointments/list.html', {
        'appointments': appointments
    })

def save_appointment_result(request, pk):
    # بررسی کنید که کاربر واقعاً یک پزشک است
    if not hasattr(request.user, 'doctor'):
        # messages.error(request, 'شما دسترسی لازم برای این عملیات را ندارید.')
        return redirect('MAS:home')
    
    appointment = get_object_or_404(Appointment, pk=pk, doctor=request.user.doctor)
    
    if request.method == 'POST':
        result = request.POST.get('result', '')
        print(f"دریافت نتیجه: {result}")  # برای دیباگ
        
        # ذخیره نتایج
        appointment.result = result
        appointment.save()
        
        print(f"نتایج ذخیره شد: {appointment.result}")  # برای دیباگ
        # messages.success(request, 'نتایج با موفقیت ذخیره شد.')
    
    return redirect('MAS:appointment_detail', pk=pk)
def complete_appointment(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk, doctor=request.user.doctor)
    
    if appointment.status in ['pending', 'confirmed']:
        appointment.status = 'completed'
        appointment.save()
    
    return redirect('MAS:doctor_dashboard')

def cancel_appointment(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk, doctor=request.user.doctor)
    
    if appointment.status in ['pending', 'confirmed']:
        appointment.status = 'cancelled'
        appointment.save()
        # messages.success(request, 'نوبت با موفقیت لغو شد.')

    
    return redirect('MAS:doctor_dashboard')

def appointment_detail(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk, doctor=request.user.doctor)
    return render(request, 'doctors/appointment_detail.html', {'appointment': appointment})

@login_required
def patient_appointment_detail(request, pk):
    # فقط نوبت‌های مربوط به بیمار لاگین شده را نشان بده
    appointment = get_object_or_404(Appointment, pk=pk, patient=request.user)
    
    return render(request, 'appointments/appointment_detail.html', {
        'appointment': appointment
    })