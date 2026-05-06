from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Review
from bookings.models import Booking
from .forms import ReviewForm

@login_required
def create_review(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    
    # Determine reviewer and reviewee
    if request.user == booking.student:
        reviewee = booking.tutor.user
        dashboard_url = 'bookings:student_dashboard'
    elif request.user == booking.tutor.user:
        reviewee = booking.student
        dashboard_url = 'bookings:tutor_dashboard'
    else:
        messages.error(request, "You are not authorized to review this booking.")
        return redirect('home')
        
    if booking.status != 'completed':
        messages.error(request, "You can only review completed sessions.")
        return redirect(dashboard_url)
        
    # Check if already reviewed
    if Review.objects.filter(reviewer=request.user, booking=booking).exists():
        messages.warning(request, "You have already reviewed this session.")
        return redirect(dashboard_url)
        
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.reviewer = request.user
            review.reviewee = reviewee
            review.booking = booking
            review.save()
            messages.success(request, "Your review has been submitted.")
            return redirect(dashboard_url)
    else:
        form = ReviewForm()
        
    return render(request, 'reviews/create.html', {'form': form, 'booking': booking, 'reviewee': reviewee})
