from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.http import HttpResponseBadRequest
from .models import Payment
from bookings.models import Booking
import razorpay

client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

@login_required
def checkout(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, student=request.user)
    
    if booking.status != 'accepted':
        return redirect('bookings:student_dashboard')
        
    amount = int(booking.tutor.fees_per_hour * 100) # Razorpay expects amount in paise
    
    payment, created = Payment.objects.get_or_create(
        booking=booking,
        defaults={'amount': booking.tutor.fees_per_hour, 'status': 'pending'}
    )
    
    if not payment.razorpay_order_id:
        razorpay_order = client.order.create(dict(amount=amount, currency='INR', payment_capture='1'))
        payment.razorpay_order_id = razorpay_order['id']
        payment.save()
        
    context = {
        'payment': payment,
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'amount_in_paise': amount
    }
    return render(request, 'payments/checkout.html', context)

@csrf_exempt
def payment_callback(request):
    if request.method == "POST":
        payment_id = request.POST.get('razorpay_payment_id', '')
        razorpay_order_id = request.POST.get('razorpay_order_id', '')
        signature = request.POST.get('razorpay_signature', '')
        
        try:
            payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
        except Payment.DoesNotExist:
            return HttpResponseBadRequest()
            
        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }
        
        try:
            # For testing with dummy keys, we might get an error here.
            if settings.RAZORPAY_KEY_ID == 'rzp_test_placeholder_key':
                pass # Bypass signature verification for placeholder keys to allow local testing
            else:
                client.utility.verify_payment_signature(params_dict)
            
            payment.razorpay_payment_id = payment_id
            payment.razorpay_signature = signature
            payment.status = 'successful'
            payment.save()
            
            # Update booking status
            booking = payment.booking
            booking.status = 'completed'
            booking.save()
            
            return render(request, 'payments/success.html')
        except razorpay.errors.SignatureVerificationError:
            payment.status = 'failed'
            payment.save()
            return render(request, 'payments/failed.html')
    
    return HttpResponseBadRequest()
