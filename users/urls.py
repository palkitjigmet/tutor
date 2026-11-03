from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'users'

urlpatterns = [
    # Stepped Registration (Step 1: Email + OTP + Password)
    path('register/student/', views.register_step1_view, {'user_type': 'student'}, name='student_register'),
    path('register/tutor/', views.register_step1_view, {'user_type': 'tutor'}, name='tutor_register'),

    # Stepped Registration (Step 2: Profile Details)
    path('register/setup-profile/', views.profile_setup_view, name='profile_setup'),

    # AJAX OTP Endpoints
    path('api/send-otp/', views.send_otp_api, name='send_otp'),
    path('api/verify-otp/', views.verify_otp_api, name='verify_otp'),

    # Authentication
    path('login/', views.RoleBasedLoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    path('password-change/', views.CustomPasswordChangeView.as_view(), name='password_change'),
]
