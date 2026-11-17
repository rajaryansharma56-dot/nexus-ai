
from app.email_service import send_email

response = send_email(
    to_email="rajaryansharma56@gmail.com",
    subject="NEXUS AI - Email Delivery Test",
    html_content="""
    <h2>NEXUS AI Email Test</h2>
    <p>Your backend successfully sent this email through Resend.</p>
    <p>Email integration is working!</p>
    """
)

print("EMAIL REQUEST SENT TO RESEND")
print(response)
