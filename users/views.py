from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.urls import reverse
from django.views.generic import CreateView
from .forms import StudentSignUpForm, TutorSignUpForm
from .models import CustomUser

class RoleBasedLoginView(LoginView):
    template_name = 'users/login.html'

    def get_success_url(self):
        user = self.request.user
        if user.is_superuser or user.is_staff:
            return '/admin/'
        elif getattr(user, 'is_tutor', False):
            return reverse('bookings:tutor_dashboard')
        elif getattr(user, 'is_student', False):
            return reverse('bookings:student_dashboard')
        return reverse('home')

class StudentSignUpView(CreateView):
    model = CustomUser
    form_class = StudentSignUpForm
    template_name = 'users/register.html'

    def get_context_data(self, **kwargs):
        kwargs['user_type'] = 'student'
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return redirect('home')

class TutorSignUpView(CreateView):
    model = CustomUser
    form_class = TutorSignUpForm
    template_name = 'users/register.html'

    def get_context_data(self, **kwargs):
        kwargs['user_type'] = 'tutor'
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return redirect('tutors:profile_update')
