from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Booking
from tutors.models import TutorProfile
from .forms import BookingForm

@login_required
def create_booking(request, tutor_id):
    if not request.user.is_student:
        messages.error(request, "Only students can book sessions.")
        return redirect('tutors:detail', pk=tutor_id)

    tutor = get_object_or_404(TutorProfile, pk=tutor_id)
    
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.student = request.user
            booking.tutor = tutor
            booking.save()
            messages.success(request, f"Booking request sent to {tutor.user.get_full_name() or tutor.user.username}.")
            return redirect('bookings:student_dashboard')
    else:
        form = BookingForm()

    return render(request, 'bookings/create.html', {'form': form, 'tutor': tutor})

@login_required
def student_dashboard(request):
    if not request.user.is_student:
        return redirect('home')
    bookings = Booking.objects.filter(student=request.user).order_by('-created_at')
    return render(request, 'bookings/student_dashboard.html', {'bookings': bookings})

@login_required
def tutor_dashboard(request):
    if not request.user.is_tutor:
        return redirect('home')
    try:
        tutor_profile = request.user.tutor_profile
    except TutorProfile.DoesNotExist:
        messages.warning(request, "Please create your profile first.")
        return redirect('tutors:profile_update')
        
    bookings = Booking.objects.filter(tutor=tutor_profile).order_by('-created_at')
    return render(request, 'bookings/tutor_dashboard.html', {'bookings': bookings})

@login_required
def update_booking_status(request, booking_id, status):
    booking = get_object_or_404(Booking, pk=booking_id)
    
    if request.user.is_tutor and booking.tutor.user == request.user:
        if status in ['accepted', 'rejected', 'completed']:
            booking.status = status
            booking.save()
            messages.success(request, f"Booking status updated to {status}.")
        return redirect('bookings:tutor_dashboard')
        
    messages.error(request, "You do not have permission to do this.")
    return redirect('home')
