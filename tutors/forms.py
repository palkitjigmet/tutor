from django import forms
from .models import TutorProfile

class TutorProfileForm(forms.ModelForm):
    class Meta:
        model = TutorProfile
        fields = ['subject', 'experience', 'fees_per_hour', 'location', 'description', 'profile_image', 'availability']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
