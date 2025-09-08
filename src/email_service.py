import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional
from email_validator import validate_email, EmailNotValidError

try:
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail
    SENDGRID_AVAILABLE = True
except ImportError:
    SENDGRID_AVAILABLE = False

from config.settings import settings

logger = logging.getLogger(__name__)

class EmailService:
    """Email service for sending thank you messages"""
    
    def __init__(self):
        self.use_sendgrid = SENDGRID_AVAILABLE and bool(settings.sendgrid_api_key)
        if self.use_sendgrid:
            self.sg_client = SendGridAPIClient(api_key=settings.sendgrid_api_key)
            logger.info("Using SendGrid for email delivery")
        else:
            logger.info("Using SMTP for email delivery")
    
    def validate_email_address(self, email: str) -> bool:
        """Validate email address format"""
        try:
            validate_email(email)
            return True
        except EmailNotValidError:
            return False
    
    def send_thank_you_email(self, recipient_email: str, conversation_history: List[Dict]) -> bool:
        """Send a thank you email after conversation"""
        # Check if email is configured
        if not settings.from_email or not settings.from_name:
            logger.warning("Email not configured - skipping email send")
            return False
            
        if not self.validate_email_address(recipient_email):
            logger.error(f"Invalid email address: {recipient_email}")
            return False
        
        subject = "Thank you for visiting my portfolio!"
        html_content = self._generate_thank_you_html(conversation_history)
        text_content = self._generate_thank_you_text(conversation_history)
        
        if self.use_sendgrid:
            success = self._send_via_sendgrid(recipient_email, subject, html_content, text_content)
            if not success:
                logger.warning("SendGrid failed, falling back to SMTP")
                return self._send_via_smtp(recipient_email, subject, html_content, text_content)
            return success
        else:
            return self._send_via_smtp(recipient_email, subject, html_content, text_content)
    
    def _generate_thank_you_html(self, conversation_history: List[Dict]) -> str:
        """Generate HTML content for thank you email"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #f4f4f4; padding: 20px; text-align: center; }}
                .content {{ padding: 20px 0; }}
                .conversation {{ background-color: #f9f9f9; padding: 15px; margin: 10px 0; border-left: 4px solid #007bff; }}
                .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Thank You!</h1>
                </div>
                <div class="content">
                    <p>Hi there!</p>
                    <p>Thank you for taking the time to chat with my AI assistant and learn more about my portfolio. 
                    I really appreciate your interest!</p>
                    
                    <p>Here's a quick summary of our conversation:</p>
                    <div class="conversation">
                        <p><strong>Conversation Summary:</strong></p>
                        <p>We had a {len([msg for msg in conversation_history if msg['role'] == 'user'])} message conversation 
                        where you learned more about my background and projects.</p>
                    </div>
                    
                    <p>If you have any questions or would like to connect further, please don't hesitate to reach out!</p>
                    
                    <p>Best regards,<br>
                    {settings.from_name}</p>
                </div>
                <div class="footer">
                    <p>This email was sent automatically from my portfolio website.</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html
    
    def _generate_thank_you_text(self, conversation_history: List[Dict]) -> str:
        """Generate plain text content for thank you email"""
        text = f"""
        Thank You!
        
        Hi there!
        
        Thank you for taking the time to chat with my AI assistant and learn more about my portfolio. 
        I really appreciate your interest!
        
        We had a {len([msg for msg in conversation_history if msg['role'] == 'user'])} message conversation 
        where you learned more about my background and projects.
        
        If you have any questions or would like to connect further, please don't hesitate to reach out!
        
        Best regards,
        {settings.from_name}
        
        ---
        This email was sent automatically from my portfolio website.
        """
        return text.strip()
    
    def _send_via_sendgrid(self, recipient: str, subject: str, html_content: str, text_content: str) -> bool:
        """Send email via SendGrid"""
        try:
            message = Mail(
                from_email=settings.from_email,
                to_emails=recipient,
                subject=subject,
                html_content=html_content,
                plain_text_content=text_content
            )
            
            response = self.sg_client.send(message)
            
            if response.status_code in [200, 201, 202]:
                logger.info(f"Thank you email sent successfully to {recipient}")
                return True
            else:
                logger.error(f"SendGrid returned status code: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending email via SendGrid: {e}")
            return False
    
    def _send_via_smtp(self, recipient: str, subject: str, html_content: str, text_content: str) -> bool:
        """Send email via SMTP"""
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{settings.from_name} <{settings.from_email}>"
            msg['To'] = recipient
            
            # Add text and HTML parts
            text_part = MIMEText(text_content, 'plain')
            html_part = MIMEText(html_content, 'html')
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            # Send email
            with smtplib.SMTP(settings.smtp_server, settings.smtp_port) as server:
                server.starttls()
                server.login(settings.smtp_username, settings.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Thank you email sent successfully to {recipient}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email via SMTP: {e}")
            return False
    
    def test_email_configuration(self) -> Dict[str, bool]:
        """Test email configuration"""
        results = {
            "email_validation": False,
            "sendgrid_available": SENDGRID_AVAILABLE,
            "sendgrid_configured": bool(settings.sendgrid_api_key),
            "smtp_configured": all([
                settings.smtp_server,
                settings.smtp_port,
                settings.smtp_username,
                settings.smtp_password
            ])
        }
        
        # Test email validation
        try:
            results["email_validation"] = self.validate_email_address("test@example.com")
        except Exception:
            pass
        
        return results
