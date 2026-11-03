from django.db import models
from django.conf import settings
from decimal import Decimal
from tutors.models import TutorProfile

class Booking(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
    )
    BOOKING_TYPE_CHOICES = (
        ('single', 'Single Session'),
        ('recurring', 'Weekly Package'),
        ('custom', 'Custom Schedule'),
    )

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_bookings')
    tutor = models.ForeignKey(TutorProfile, on_delete=models.CASCADE, related_name='tutor_bookings')
    booking_type = models.CharField(max_length=20, choices=BOOKING_TYPE_CHOICES, default='single')
    session_count = models.PositiveIntegerField(default=1)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    date = models.DateField(help_text="Date of first session or single session")
    time = models.TimeField(help_text="Time of session")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_total_price(self):
        if self.total_price is not None and self.total_price > 0:
            return self.total_price
        rate = getattr(self.tutor, 'fees_per_hour', 0) or 0
        return Decimal(str(rate)) * (self.session_count or 1)

    def __str__(self):
        return f"{self.student.username} - {self.get_booking_type_display()} with {self.tutor.user.username} ({self.session_count} session{'s' if self.session_count > 1 else ''})"


class BookingSession(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='sessions')
    session_number = models.PositiveIntegerField(default=1)
    date = models.DateField()
    time = models.TimeField()
    is_completed = models.BooleanField(default=False)

    class Meta:
        ordering = ['date', 'time']

    def __str__(self):
        return f"Session #{self.session_number} on {self.date} at {self.time} (Booking {self.booking_id})"
