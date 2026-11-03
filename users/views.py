import json
import time
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib import messages
from django.urls import reverse
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.forms import AuthenticationForm

from .forms import (
    CustomPasswordChangeForm,
    Step1RegisterForm,
    ProfileSetupForm
)
from .models import CustomUser
from .utils import generate_otp, send_otp_email
from tutors.models import TutorProfile

class EmailOrUsernameAuthenticationForm(AuthenticationForm):
    def clean(self):
        identifier = self.cleaned_data.get('username', '').strip()

        # If the user entered an email, find the associated username
        if identifier and '@' in identifier:
            user = CustomUser.objects.filter(
                email__iexact=identifier
            ).first()

            if user:
                self.cleaned_data['username'] = user.get_username()

        return super().clean()


class RoleBasedLoginView(LoginView):
    template_name = 'users/login.html'
    authentication_form = EmailOrUsernameAuthenticationForm

    def get_success_url(self):
        user = self.request.user

        if user.is_superuser or user.is_staff:
            return '/admin/'
        elif getattr(user, 'is_tutor', False):
            return reverse('bookings:tutor_dashboard')
        elif getattr(user, 'is_student', False):
            return reverse('bookings:student_dashboard')

        return reverse('home')

class CustomPasswordChangeView(PasswordChangeView):
    form_class = CustomPasswordChangeForm
    template_name = 'users/password_change.html'

    def get_success_url(self):
        messages.success(self.request, "Your password has been changed successfully!")
        user = self.request.user
        if getattr(user, 'is_tutor', False):
            return reverse('bookings:tutor_dashboard')
        elif getattr(user, 'is_student', False):
            return reverse('bookings:student_dashboard')
        elif user.is_superuser or user.is_staff:
            return '/admin/'
        return reverse('home')

# AJAX API: Send OTP to email
@require_POST
def send_otp_api(request):
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body.decode('utf-8'))
            email = data.get('email', '').strip().lower()
        else:
            email = request.POST.get('email', '').strip().lower()
    except Exception:
        email = request.POST.get('email', '').strip().lower()

    if not email:
        return JsonResponse({'success': False, 'message': 'Please enter a valid Gmail / email address.'}, status=400)

    # Check if email is already registered
    if CustomUser.objects.filter(email__iexact=email).exists():
        return JsonResponse({'success': False, 'message': 'An account with this email address already exists. Please log in instead.'}, status=400)

    otp = generate_otp()
    request.session['registration_otp'] = {
        'code': otp,
        'email': email,
        'timestamp': time.time(),
        'verified': False
    }
    request.session.modified = True

    success, err_msg = send_otp_email(email, otp)
    if not success:
        return JsonResponse({
            'success': False,
            'message': f'Could not send email: {err_msg}. Please verify your Gmail SMTP credentials in settings.py.'
        }, status=500)

    return JsonResponse({
        'success': True,
        'message': f'Verification code sent to {email}. Please check your inbox (and spam folder)!'
    })

# AJAX API: Verify entered OTP
@require_POST
def verify_otp_api(request):
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body.decode('utf-8'))
            entered_otp = str(data.get('otp', '')).strip()
            email = data.get('email', '').strip().lower()
        else:
            entered_otp = str(request.POST.get('otp', '')).strip()
            email = request.POST.get('email', '').strip().lower()
    except Exception:
        entered_otp = str(request.POST.get('otp', '')).strip()
        email = request.POST.get('email', '').strip().lower()

    session_otp_data = request.session.get('registration_otp')
    if not session_otp_data:
        return JsonResponse({'success': False, 'message': 'No active OTP request found. Please click "Send OTP" first.'}, status=400)

    stored_email = session_otp_data.get('email', '').strip().lower()
    stored_code = str(session_otp_data.get('code', '')).strip()
    timestamp = session_otp_data.get('timestamp', 0)

    if email != stored_email:
        return JsonResponse({'success': False, 'message': 'The email entered does not match the address the OTP was sent to.'}, status=400)

    # Check 10-minute expiry
    if time.time() - timestamp > 600:
        return JsonResponse({'success': False, 'message': 'This verification code has expired. Please request a new one.'}, status=400)

    if entered_otp != stored_code:
        return JsonResponse({'success': False, 'message': 'Incorrect verification code. Please check and try again.'}, status=400)

    # Mark as verified
    session_otp_data['verified'] = True
    request.session['registration_otp'] = session_otp_data
    request.session['registration_verified_email'] = email
    request.session.modified = True

    return JsonResponse({
        'success': True,
        'message': 'Email verified successfully! You can now set your password below.'
    })

# Step 1: Register Email & Set Password
def register_step1_view(request, user_type='student'):
    if user_type not in ['student', 'tutor']:
        user_type = 'student'

    if request.user.is_authenticated:
        return redirect('home')

    session_otp_data = request.session.get('registration_otp', {})

    if request.method == 'POST':
        form = Step1RegisterForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            # Security check: Ensure email was verified via OTP in this session
            if not session_otp_data.get('verified') or session_otp_data.get('email') != email:
                form.add_error(None, "Please verify your email address with the 6-digit OTP code before proceeding.")
                return render(request, 'users/register.html', {
                    'form': form,
                    'user_type': user_type,
                    'is_verified': False,
                    'verified_email': ''
                })

            # Save in session and redirect to Step 2
            request.session['registration_pending'] = {
                'email': email,
                'password': password,
                'user_type': user_type
            }
            request.session.modified = True
            return redirect('users:profile_setup')
    else:
        verified_email = request.session.get('registration_verified_email', '')
        initial = {'email': verified_email} if verified_email else {}
        form = Step1RegisterForm(initial=initial)

    is_verified = session_otp_data.get('verified', False)

    return render(request, 'users/register.html', {
        'form': form,
        'user_type': user_type,
        'is_verified': is_verified,
        'verified_email': session_otp_data.get('email', '') if is_verified else ''
    })

# Step 2: Set Username & Details
def profile_setup_view(request):
    reg_data = request.session.get('registration_pending')
    if not reg_data:
        messages.warning(request, "Please enter your email, verify OTP, and set your password first.")
        return redirect('users:student_register')

    user_type = reg_data.get('user_type', 'student')
    email = reg_data.get('email')
    password = reg_data.get('password')

    if request.method == 'POST':
        form = ProfileSetupForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']

            is_student = (user_type == 'student')
            is_tutor = (user_type == 'tutor')

            user = CustomUser.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                is_student=is_student,
                is_tutor=is_tutor
            )

            if is_tutor:
                TutorProfile.objects.get_or_create(
                    user=user,
                    defaults={'subject': '', 'fees_per_hour': 0, 'experience': 0}
                )

            # Clean up registration session
            for key in ['registration_otp', 'registration_pending', 'registration_verified_email']:
                if key in request.session:
                    del request.session[key]
            request.session.modified = True

            # Automatically log in the user
            login(request, user)

            if is_tutor:
                messages.success(request, f"Welcome to TutorMatch, {user.first_name or user.username}! Now complete your tutor profile details.")
                return redirect('tutors:profile_update')
            else:
                messages.success(request, f"Welcome to TutorMatch, {user.first_name or user.username}! Your student account has been created.")
                return redirect('home')
    else:
        form = ProfileSetupForm()

    return render(request, 'users/profile_setup.html', {
        'form': form,
        'email': email,
        'user_type': user_type
    })
