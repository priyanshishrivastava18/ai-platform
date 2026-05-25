import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings
from datetime import datetime
import asyncio

class EmailService:
    def __init__(self):
        self.smtp_server = settings.SMTP_SERVER
        self.smtp_port = settings.SMTP_PORT
        self.sender_email = settings.EMAIL_ADDRESS
        self.sender_password = settings.EMAIL_PASSWORD
    
    async def send_meeting_report(self, 
                                  recipients: list, 
                                  meeting_title: str,
                                  summary: str,
                                  key_points: list,
                                  action_items: list) -> dict:
        """Send comprehensive meeting report via email"""
        try:
            # Create email content
            html_content = self._create_html_report(
                meeting_title, summary, key_points, action_items
            )
            
            # Send email in thread to avoid blocking
            await asyncio.to_thread(
                self._send_smtp_email,
                recipients,
                f"Meeting Report: {meeting_title}",
                html_content
            )
            
            return {"status": "sent", "recipients": recipients}
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _send_smtp_email(self, recipients: list, subject: str, html_content: str):
        """Send email via SMTP"""
        try:
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                
                # Create message
                message = MIMEMultipart("alternative")
                message["Subject"] = subject
                message["From"] = self.sender_email
                message["To"] = ", ".join(recipients)
                
                # Attach HTML content
                message.attach(MIMEText(html_content, "html"))
                
                # Send
                server.sendmail(self.sender_email, recipients, message.as_string())
        except Exception as e:
            print(f"Email error: {e}")
            raise
    
    def _create_html_report(self, meeting_title: str, summary: str, 
                           key_points: list, action_items: list) -> str:
        """Create formatted HTML report"""
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        
        key_points_html = "".join(
            f"<li>{point}</li>" for point in (key_points or [])
        )
        
        action_items_html = "".join(
            f"<li><strong>{item.get('owner', 'Unassigned')}:</strong> {item.get('item', '')}</li>"
            for item in (action_items or [])
        )
        
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <h2 style="color: #2c3e50;">{meeting_title}</h2>
                <p><em>Report generated on {timestamp}</em></p>
                
                <h3 style="color: #34495e;">Executive Summary</h3>
                <p>{summary}</p>
                
                <h3 style="color: #34495e;">Key Discussion Points</h3>
                <ul>
                    {key_points_html or "<li>No key points extracted</li>"}
                </ul>
                
                <h3 style="color: #34495e;">Action Items</h3>
                <ul>
                    {action_items_html or "<li>No action items identified</li>"}
                </ul>
                
                <hr style="border: none; border-top: 1px solid #bdc3c7; margin-top: 30px;">
                <p style="color: #7f8c8d; font-size: 12px;">
                    This is an automated report from the AI Meeting Platform.
                </p>
            </body>
        </html>
        """
        return html

# Singleton instance
email_service = EmailService()
