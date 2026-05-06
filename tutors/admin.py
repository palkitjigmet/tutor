from django.contrib import admin
from .models import TutorProfile

@admin.register(TutorProfile)
class TutorProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'subject', 'experience', 'fees_per_hour', 'location')
    search_fields = ('user__username', 'subject', 'location')
    list_filter = ('subject', 'location')
