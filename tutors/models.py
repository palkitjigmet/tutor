from django.db import models
from django.conf import settings

class TutorProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tutor_profile')
    subject = models.CharField(max_length=100)
    experience = models.PositiveIntegerField(help_text="Experience in years", default=0)
    fees_per_hour = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    profile_image = models.ImageField(upload_to='tutor_profiles/', blank=True, null=True)
    availability = models.CharField(max_length=200, blank=True, help_text="e.g., Weekdays 4PM - 8PM")

    def __str__(self):
        return f"{self.user.username}'s Profile"
