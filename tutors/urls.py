from django.urls import path
from . import views

app_name = 'tutors'

urlpatterns = [
    path('', views.TutorListView.as_view(), name='list'),
    path('<int:pk>/', views.TutorDetailView.as_view(), name='detail'),
    path('profile/', views.TutorProfileUpdateView.as_view(), name='profile_update'),
]
