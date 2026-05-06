from django.urls import path
from . import views

app_name = 'bookings'

urlpatterns = [
    path('book/<int:tutor_id>/', views.create_booking, name='create'),
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('dashboard/tutor/', views.tutor_dashboard, name='tutor_dashboard'),
    path('update/<int:booking_id>/<str:status>/', views.update_booking_status, name='update_status'),
]
