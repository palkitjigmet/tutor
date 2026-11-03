from datetime import datetime, timedelta
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Booking, BookingSession
from tutors.models import TutorProfile
from reviews.models import Review
from .forms import BookingForm

@login_required
def create_booking(request, tutor_id):
    if not request.user.is_student:
        messages.error(request, "Only students can book sessions.")
        return redirect('tutors:detail', pk=tutor_id)

    tutor = get_object_or_404(TutorProfile, pk=tutor_id)
    tutor_name = tutor.user.get_full_name() or tutor.user.username

    if request.method == 'POST':
        booking_mode = request.POST.get('booking_mode', 'single')

        # 1. RECURRING WEEKLY SESSIONS
        if booking_mode == 'recurring':
            start_date_str = request.POST.get('recurring_start_date')
            time_str = request.POST.get('recurring_time')
            try:
                session_count = int(request.POST.get('session_count', 1))
            except (ValueError, TypeError):
                session_count = 1

            if not start_date_str or not time_str:
                messages.error(request, "Please choose both a start date and time for your recurring sessions.")
                return render(request, 'bookings/create.html', {'tutor': tutor})

            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                parsed_time = datetime.strptime(time_str[:5], '%H:%M').time()
            except ValueError:
                messages.error(request, "Invalid date or time format.")
                return render(request, 'bookings/create.html', {'tutor': tutor})

            session_count = max(1, min(session_count, 12))
            total_price = Decimal(str(tutor.fees_per_hour or 0)) * session_count

            # Create ONE single booking request for the tutor containing all weekly sessions
            booking = Booking.objects.create(
                student=request.user,
                tutor=tutor,
                booking_type='recurring',
                session_count=session_count,
                total_price=total_price,
                date=start_date,
                time=parsed_time,
                status='pending'
            )

            for i in range(session_count):
                session_date = start_date + timedelta(weeks=i)
                BookingSession.objects.create(
                    booking=booking,
                    session_number=i + 1,
                    date=session_date,
                    time=parsed_time,
                )

            messages.success(request, f"Successfully sent a {session_count}-session weekly package request to {tutor_name}!")
            return redirect('bookings:student_dashboard')

        # 2. CUSTOM MULTIPLE DATES
        elif booking_mode == 'custom':
            dates = request.POST.getlist('custom_dates[]')
            times = request.POST.getlist('custom_times[]')

            valid_slots = []
            for d_str, t_str in zip(dates, times):
                if d_str and t_str:
                    try:
                        d = datetime.strptime(d_str, '%Y-%m-%d').date()
                        t = datetime.strptime(t_str[:5], '%H:%M').time()
                        valid_slots.append((d, t))
                    except ValueError:
                        continue

            if not valid_slots:
                messages.error(request, "Please add at least one valid date and time.")
                return render(request, 'bookings/create.html', {'tutor': tutor})

            session_count = len(valid_slots)
            total_price = Decimal(str(tutor.fees_per_hour or 0)) * session_count

            # Create ONE single booking request with all custom session dates
            booking = Booking.objects.create(
                student=request.user,
                tutor=tutor,
                booking_type='custom',
                session_count=session_count,
                total_price=total_price,
                date=valid_slots[0][0],
                time=valid_slots[0][1],
                status='pending'
            )

            for idx, (d, t) in enumerate(valid_slots, start=1):
                BookingSession.objects.create(
                    booking=booking,
                    session_number=idx,
                    date=d,
                    time=t,
                )

            messages.success(request, f"Successfully sent a {session_count}-session request to {tutor_name}!")
            return redirect('bookings:student_dashboard')

        # 3. SINGLE SESSION (DEFAULT)
        else:
            date_str = request.POST.get('date')
            time_str = request.POST.get('time')
            if date_str and time_str:
                try:
                    d = datetime.strptime(date_str, '%Y-%m-%d').date()
                    t = datetime.strptime(time_str[:5], '%H:%M').time()
                    total_price = Decimal(str(tutor.fees_per_hour or 0))
                    booking = Booking.objects.create(
                        student=request.user,
                        tutor=tutor,
                        booking_type='single',
                        session_count=1,
                        total_price=total_price,
                        date=d,
                        time=t,
                        status='pending'
                    )
                    BookingSession.objects.create(
                        booking=booking,
                        session_number=1,
                        date=d,
                        time=t,
                    )
                    messages.success(request, f"Booking request sent to {tutor_name}.")
                    return redirect('bookings:student_dashboard')
                except ValueError:
                    messages.error(request, "Invalid date or time provided.")
            else:
                messages.error(request, "Please choose both a date and time.")

    return render(request, 'bookings/create.html', {'tutor': tutor})

@login_required
def student_dashboard(request):
    if not request.user.is_student:
        return redirect('home')
    bookings = Booking.objects.filter(student=request.user).select_related('tutor__user').prefetch_related('sessions').order_by('-created_at')
    
    # Map reviewed bookings
    my_reviews = Review.objects.filter(reviewer=request.user).select_related('reviewee', 'booking').order_by('-created_at')
    reviewed_booking_ids = {r.booking_id: r for r in my_reviews if r.booking_id}
    for booking in bookings:
        booking.user_review = reviewed_booking_ids.get(booking.id)
        
    completed_count = bookings.filter(status='completed').count()
    upcoming_count = bookings.filter(status='accepted').count()
    pending_count = bookings.filter(status='pending').count()

    return render(request, 'bookings/student_dashboard.html', {
        'bookings': bookings,
        'my_reviews': my_reviews,
        'completed_count': completed_count,
        'upcoming_count': upcoming_count,
        'pending_count': pending_count,
    })

@login_required
def tutor_dashboard(request):
    if not request.user.is_tutor:
        return redirect('home')
    try:
        tutor_profile = request.user.tutor_profile
    except TutorProfile.DoesNotExist:
        messages.warning(request, "Please create your profile first.")
        return redirect('tutors:profile_update')
        
    bookings = Booking.objects.filter(tutor=tutor_profile).select_related('student').prefetch_related('sessions').order_by('-created_at')
    reviews = Review.objects.filter(reviewee=request.user).select_related('reviewer', 'booking').order_by('-created_at')
    
    reviews_count = reviews.count()
    avg_rating = round(sum(r.rating for r in reviews) / reviews_count, 1) if reviews_count > 0 else None
    
    pending_count = bookings.filter(status='pending').count()
    accepted_count = bookings.filter(status='accepted').count()
    completed_count = bookings.filter(status='completed').count()
    rejected_count = bookings.filter(status='rejected').count()

    return render(request, 'bookings/tutor_dashboard.html', {
        'bookings': bookings,
        'reviews': reviews,
        'reviews_count': reviews_count,
        'avg_rating': avg_rating,
        'tutor_profile': tutor_profile,
        'pending_count': pending_count,
        'accepted_count': accepted_count,
        'completed_count': completed_count,
        'rejected_count': rejected_count,
    })

@login_required
def update_booking_status(request, booking_id, status):
    booking = get_object_or_404(Booking, pk=booking_id)
    
    if request.user.is_tutor and booking.tutor.user == request.user:
        if status in ['accepted', 'rejected', 'completed']:
            booking.status = status
            booking.save()
            if status == 'completed':
                booking.sessions.update(is_completed=True)
            messages.success(request, f"Booking status updated to {status}.")
        return redirect('bookings:tutor_dashboard')
        
    messages.error(request, "You do not have permission to do this.")
    return redirect('home')
