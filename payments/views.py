
from decimal import Decimal, ROUND_HALF_UP

import razorpay

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.csrf import csrf_exempt

from .models import Payment
from bookings.models import Booking


def get_razorpay_client():
    key_id = settings.RAZORPAY_KEY_ID
    key_secret = settings.RAZORPAY_KEY_SECRET

    if (
        not key_id
        or not key_secret
        or not key_id.startswith("rzp_test_")
        or key_id == "rzp_test_placeholder_key"
        or key_secret == "rzp_test_placeholder_secret"
    ):
        raise RuntimeError("Configure valid Razorpay test API keys first.")

    return razorpay.Client(auth=(key_id, key_secret))


@login_required
def checkout(request, booking_id):
    booking = get_object_or_404(
        Booking,
        pk=booking_id,
        student=request.user,
    )

    if booking.status != "accepted":
        return redirect("bookings:student_dashboard")

    amount = Decimal(
        str(booking.get_total_price())
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    amount_paise = int(amount * 100)

    if amount_paise <= 0:
        return render(
            request,
            "payments/failed.html",
            status=400,
            context={"error_message": "Invalid payment amount."},
        )

    try:
        client = get_razorpay_client()

        payment, created = Payment.objects.get_or_create(
            booking=booking,
            defaults={"amount": amount, "status": "pending"},
        )

        if payment.status == "successful":
            return render(
                request,
                "payments/success.html",
                {"booking": booking, "payment": payment},
            )

        # Create a new order if the amount changed or no valid order exists.
        if (
            payment.amount != amount
            or not payment.razorpay_order_id
            or payment.razorpay_order_id.startswith("order_demo_")
        ):
            order = client.order.create(
                {
                    "amount": amount_paise,
                    "currency": "INR",
                    "receipt": f"booking_{booking.pk}",
                }
            )

            payment.amount = amount
            payment.razorpay_order_id = order["id"]
            payment.razorpay_payment_id = None
            payment.razorpay_signature = None
            payment.status = "pending"
            payment.save()

    except Exception:
        return render(
            request,
            "payments/failed.html",
            status=502,
            context={
                "error_message": (
                    "Unable to create a payment order. "
                    "Check your test configuration and try again."
                )
            },
        )

    return render(
        request,
        "payments/checkout.html",
        {
            "payment": payment,
            "razorpay_key_id": settings.RAZORPAY_KEY_ID,
            "amount_in_paise": amount_paise,
            "is_demo_mode": False,
        },
    )


@csrf_exempt
def payment_callback(request):
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid request method.")

    payment_id = request.POST.get("razorpay_payment_id", "")
    order_id = request.POST.get("razorpay_order_id", "")
    signature = request.POST.get("razorpay_signature", "")

    if not payment_id or not order_id or not signature:
        return HttpResponseBadRequest("Missing payment details.")

    try:
        client = get_razorpay_client()

        with transaction.atomic():
            payment = Payment.objects.select_for_update().get(
                razorpay_order_id=order_id
            )

            # Verify the signature returned for this order.
            client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": order_id,
                    "razorpay_payment_id": payment_id,
                    "razorpay_signature": signature,
                }
            )

            # Confirm the payment is actually captured by Razorpay.
            gateway_payment = client.payment.fetch(payment_id)

            expected_amount = int(
                Decimal(str(payment.amount)) * 100
            )

            if (
                gateway_payment.get("order_id") != order_id
                or gateway_payment.get("status") != "captured"
                or gateway_payment.get("amount") != expected_amount
                or gateway_payment.get("currency") != "INR"
            ):
                return render(
                    request,
                    "payments/failed.html",
                    status=400,
                    context={
                        "error_message": (
                            "Razorpay has not confirmed a captured payment."
                        )
                    },
                )

            # Make repeated callbacks for the same payment harmless.
            if payment.status == "successful":
                if payment.razorpay_payment_id != payment_id:
                    return HttpResponseBadRequest(
                        "Payment does not match."
                    )
            else:
                payment.razorpay_payment_id = payment_id
                payment.razorpay_signature = signature
                payment.status = "successful"
                payment.save()

            booking = payment.booking
            if booking.status == "accepted":
                booking.status = "completed"
                booking.save(update_fields=["status"])

        return render(
            request,
            "payments/success.html",
            {"booking": booking, "payment": payment},
        )

    except Payment.DoesNotExist:
        return HttpResponseBadRequest("Unknown payment order.")

    except razorpay.errors.SignatureVerificationError:
        return render(
            request,
            "payments/failed.html",
            status=400,
            context={
                "error_message": "Payment signature verification failed."
            },
        )

    except Exception:
        return render(
            request,
            "payments/failed.html",
            status=502,
            context={
                "error_message": (
                    "Unable to verify payment. Check the payment status "
                    "before attempting another payment."
                )
            },
        )
