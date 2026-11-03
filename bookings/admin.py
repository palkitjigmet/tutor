from django.contrib import admin
from .models import Booking, BookingSession

class BookingSessionInline(admin.TabularInline):
    model = BookingSession
    extra = 0

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'tutor', 'booking_type', 'session_count', 'total_price', 'date', 'time', 'status', 'created_at')
    list_filter = ('booking_type', 'status', 'date')
    search_fields = ('student__username', 'tutor__user__username')
    inlines = [BookingSessionInline]

@admin.register(BookingSession)
class BookingSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'session_number', 'date', 'time', 'is_completed')
    list_filter = ('is_completed', 'date')
