import random
import time
from django.core.mail import send_mail
from django.conf import settings
from django.utils.html import strip_tags

def generate_otp():
    """Generate a random 6-digit OTP string."""
    return str(random.randint(100000, 999999))

def send_otp_email(to_email, otp):
    """
    Send a styled OTP email to the given address.
    Falls back gracefully to console logging if SMTP fails or credentials aren't configured yet.
    """
    subject = f"TutorMatch - Email Verification OTP"
    
    html_message = f"""
    <div style="font-family: Arial, sans-serif; max-width: 500px; margin: 0 auto; padding: 30px; border: 1px solid #DFEBF7; border-radius: 16px; background-color: #ffffff;">
        <div style="text-align: center; margin-bottom: 20px;">
            <h1 style="color: #397DBB; font-size: 26px; margin: 0; font-weight: 800;">TutorMatch</h1>
            <p style="color: #183B5B; font-size: 16px; margin: 5px 0 0; font-weight: 600;">Email Verification</p>
        </div>
        
        <p style="color: #4a5568; font-size: 15px; line-height: 1.5;">
            Hello,
        </p>
        <p style="color: #4a5568; font-size: 15px; line-height: 1.5;">
            Thank you for registering on <strong>TutorMatch</strong>. To verify your email address, please enter the following 6-digit verification code:
        </p>
        
        <div style="text-align: center; margin: 30px 0;">
            <div style="display: inline-block; background-color: #E8F3FE; border: 2px dashed #397DBB; padding: 14px 28px; border-radius: 12px;">
                <span style="font-size: 34px; font-weight: 800; letter-spacing: 8px; color: #183B5B; font-family: monospace;">
                    {otp}
                </span>
            </div>
        </div>
        
        <p style="color: #718096; font-size: 13px; margin-bottom: 5px;">
            ⏰ This code will expire in <strong>10 minutes</strong>.
        </p>
        <p style="color: #a0aec0; font-size: 12px; margin-top: 0;">
            If you did not request this verification code, please disregard this email.
        </p>
        
        <hr style="border: none; border-top: 1px solid #DFEBF7; margin: 25px 0 15px;" />
        <p style="text-align: center; color: #a0aec0; font-size: 12px; margin: 0;">
            &copy; TutorMatch Platform. All rights reserved.
        </p>
    </div>
    """
    
    plain_message = f"Your TutorMatch verification code is: {otp}. This code is valid for 10 minutes."
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', None) or getattr(settings, 'EMAIL_HOST_USER', 'noreply@tutormatch.com')

    print(f"\n==========================================")
    print(f"[OTP SERVICE] Target: {to_email}")
    print(f"[OTP SERVICE] Code:   {otp}")
    print(f"==========================================\n")

    try:
        # If user has set EMAIL_HOST_USER, send real email via SMTP
        if getattr(settings, 'EMAIL_HOST_USER', None):
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=from_email,
                recipient_list=[to_email],
                html_message=html_message,
                fail_silently=False
            )
            return True, None
        else:
            # In development/test mode without credentials, OTP is printed to console
            return True, "Dev mode: printed to console"
    except Exception as e:
        print(f"[OTP SERVICE ERROR] Failed to send email via SMTP: {e}")
        # Return error details so user is informed if SMTP credentials need attention
        return False, str(e)
