from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'users'

urlpatterns = [
    path('register/student/', views.StudentSignUpView.as_view(), name='student_register'),
    path('register/tutor/', views.TutorSignUpView.as_view(), name='tutor_register'),
    path('login/', auth_views.LoginView.as_view(template_name='users/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
]
