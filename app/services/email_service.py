import asyncio
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from jinja2 import Template
from typing import List, Optional
import logging

from app.config.settings import settings

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD
        self.mail_from = settings.MAIL_FROM
        self.mail_from_name = settings.MAIL_FROM_NAME

    async def _send_email(
        self,
        recipients: List[str],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> bool:
        """Send email via SMTP"""
        try:
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = f"{self.mail_from_name} <{self.mail_from}>"
            message["To"] = ", ".join(recipients)

            # Add text part if provided
            if text_content:
                text_part = MIMEText(text_content, "plain")
                message.attach(text_part)

            # Add HTML part
            html_part = MIMEText(html_content, "html")
            message.attach(html_part)

            # Send email
            await aiosmtplib.send(
                message,
                hostname=self.smtp_host,
                port=self.smtp_port,
                start_tls=True,
                username=self.smtp_user,
                password=self.smtp_password,
            )

            logger.info(f"Email sent successfully to {recipients}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False

    async def send_verification_email(self, email: str, verification_token: str) -> bool:
        """Send email verification email"""
        verification_url = f"{settings.FRONTEND_URL}/verify-email?token={verification_token}"
        
        html_template = Template("""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Verify Your Email</title>
            <style>
                body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
                .container { max-width: 600px; margin: 0 auto; padding: 20px; }
                .header { background-color: #007bff; color: white; padding: 20px; text-align: center; }
                .content { padding: 20px; background-color: #f8f9fa; }
                .button { display: inline-block; padding: 12px 24px; background-color: #007bff; color: white; text-decoration: none; border-radius: 4px; margin: 20px 0; }
                .footer { text-align: center; padding: 20px; color: #666; font-size: 12px; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Welcome to {{ app_name }}!</h1>
                </div>
                <div class="content">
                    <h2>Please verify your email address</h2>
                    <p>Thank you for signing up! To complete your registration, please click the button below to verify your email address:</p>
                    <p><a href="{{ verification_url }}" class="button">Verify Email Address</a></p>
                    <p>Or copy and paste this link into your browser:</p>
                    <p><a href="{{ verification_url }}">{{ verification_url }}</a></p>
                    <p>This link will expire in 24 hours.</p>
                    <p>If you didn't create an account, you can safely ignore this email.</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 {{ app_name }}. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """)

        html_content = html_template.render(
            app_name=self.mail_from_name,
            verification_url=verification_url
        )

        text_content = f"""
        Welcome to {self.mail_from_name}!
        
        Please verify your email address by clicking the following link:
        {verification_url}
        
        This link will expire in 24 hours.
        
        If you didn't create an account, you can safely ignore this email.
        """

        return await self._send_email(
            recipients=[email],
            subject="Verify Your Email Address",
            html_content=html_content,
            text_content=text_content
        )

    async def send_password_reset_email(self, email: str, reset_token: str) -> bool:
        """Send password reset email"""
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
        
        html_template = Template("""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Reset Your Password</title>
            <style>
                body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
                .container { max-width: 600px; margin: 0 auto; padding: 20px; }
                .header { background-color: #dc3545; color: white; padding: 20px; text-align: center; }
                .content { padding: 20px; background-color: #f8f9fa; }
                .button { display: inline-block; padding: 12px 24px; background-color: #dc3545; color: white; text-decoration: none; border-radius: 4px; margin: 20px 0; }
                .footer { text-align: center; padding: 20px; color: #666; font-size: 12px; }
                .warning { background-color: #fff3cd; border: 1px solid #ffeaa7; padding: 10px; border-radius: 4px; margin: 10px 0; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Password Reset Request</h1>
                </div>
                <div class="content">
                    <h2>Reset your password</h2>
                    <p>We received a request to reset your password. Click the button below to create a new password:</p>
                    <p><a href="{{ reset_url }}" class="button">Reset Password</a></p>
                    <p>Or copy and paste this link into your browser:</p>
                    <p><a href="{{ reset_url }}">{{ reset_url }}</a></p>
                    <div class="warning">
                        <strong>Security Notice:</strong> This link will expire in 1 hour for your security.
                    </div>
                    <p>If you didn't request a password reset, you can safely ignore this email. Your password will remain unchanged.</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 {{ app_name }}. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """)

        html_content = html_template.render(
            app_name=self.mail_from_name,
            reset_url=reset_url
        )

        text_content = f"""
        Password Reset Request
        
        We received a request to reset your password. Click the following link to create a new password:
        {reset_url}
        
        This link will expire in 1 hour for your security.
        
        If you didn't request a password reset, you can safely ignore this email.
        """

        return await self._send_email(
            recipients=[email],
            subject="Reset Your Password",
            html_content=html_content,
            text_content=text_content
        )

    async def send_welcome_email(self, email: str, first_name: str) -> bool:
        """Send welcome email after successful verification"""
        html_template = Template("""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Welcome!</title>
            <style>
                body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
                .container { max-width: 600px; margin: 0 auto; padding: 20px; }
                .header { background-color: #28a745; color: white; padding: 20px; text-align: center; }
                .content { padding: 20px; background-color: #f8f9fa; }
                .footer { text-align: center; padding: 20px; color: #666; font-size: 12px; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Welcome, {{ first_name }}!</h1>
                </div>
                <div class="content">
                    <h2>Your account is now active</h2>
                    <p>Congratulations! Your email has been successfully verified and your account is now active.</p>
                    <p>You can now enjoy all the features of {{ app_name }}.</p>
                    <p>If you have any questions, feel free to contact our support team.</p>
                </div>
                <div class="footer">
                    <p>&copy; 2024 {{ app_name }}. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """)

        html_content = html_template.render(
            first_name=first_name,
            app_name=self.mail_from_name
        )

        text_content = f"""
        Welcome, {first_name}!
        
        Your account is now active.
        
        Congratulations! Your email has been successfully verified and your account is now active.
        You can now enjoy all the features of {self.mail_from_name}.
        
        If you have any questions, feel free to contact our support team.
        """

        return await self._send_email(
            recipients=[email],
            subject=f"Welcome to {self.mail_from_name}!",
            html_content=html_content,
            text_content=text_content
        )


# Service instance
email_service = EmailService()