from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content
from jinja2 import Environment, FileSystemLoader, select_autoescape
from typing import Dict, List, Optional
import os
import logging
from datetime import datetime
from app.core.config import settings
from app.core.monitoring import track_email_sent

logger = logging.getLogger(__name__)

class EmailService:
    """Comprehensive email service with SendGrid"""
    
    def __init__(self):
        self.api_key = settings.sendgrid_api_key
        if self.api_key:
            self.client = SendGridAPIClient(self.api_key)
        else:
            self.client = None
            logger.warning("SendGrid API key not configured - emails will be logged only")
        
        self.from_email = settings.sendgrid_from_email
        self.from_name = settings.sendgrid_from_name
        
        # Setup Jinja2 template environment
        self.template_env = Environment(
            loader=FileSystemLoader('app/templates/email'),
            autoescape=select_autoescape(['html', 'xml'])
        )
    
    def render_template(self, template_name: str, context: Dict) -> str:
        """Render email template with context"""
        try:
            template = self.template_env.get_template(template_name)
            return template.render(**context)
        except Exception as e:
            logger.error("template_rendering_error", template=template_name, error=str(e))
            raise
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: str = None
    ) -> bool:
        """Send email via SendGrid"""
        try:
            if not self.client:
                logger.info("email_sent_mock", to=to_email, subject=subject)
                track_email_sent("mock", "success")
                return True
            
            message = Mail(
                from_email=Email(self.from_email, self.from_name),
                to_emails=To(to_email),
                subject=subject,
                html_content=html_content,
                plain_text_content=text_content
            )
            
            response = self.client.send(message)
            logger.info("email_sent", to=to_email, status=response.status_code)
            track_email_sent("sendgrid", "success")
            return True
            
        except Exception as e:
            logger.error("email_send_failed", to=to_email, error=str(e))
            track_email_sent("sendgrid", "failed")
            return False
    
    async def send_welcome_email(self, user_email: str, user_name: str, activation_link: str):
        """Send welcome email with activation link"""
        context = {
            "user_name": user_name,
            "activation_link": activation_link,
            "year": datetime.now().year
        }
        html_content = self.render_template("welcome_email.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject="Welcome to Marketing Platform! 🎉",
            html_content=html_content
        )
    
    async def send_password_reset(self, user_email: str, reset_link: str):
        """Send password reset email"""
        context = {
            "reset_link": reset_link,
            "expiry_hours": 24
        }
        html_content = self.render_template("password_reset.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject="Reset Your Password",
            html_content=html_content
        )
    
    async def send_post_success(self, user_email: str, post_title: str, platform: str):
        """Send post published success notification"""
        context = {
            "post_title": post_title,
            "platform": platform,
            "published_at": datetime.now()
        }
        html_content = self.render_template("post_published_success.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"✅ Post published successfully on {platform}",
            html_content=html_content
        )
    
    async def send_post_failed(self, user_email: str, post_title: str, platform: str, error: str):
        """Send post failed notification"""
        context = {
            "post_title": post_title,
            "platform": platform,
            "error": error,
            "support_link": "https://yourdomain.com/support"
        }
        html_content = self.render_template("post_failed_notification.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"❌ Post failed to publish on {platform}",
            html_content=html_content
        )
    
    async def send_monthly_report(self, user_email: str, report_data: Dict):
        """Send monthly performance report"""
        context = {
            "month": datetime.now().strftime("%B %Y"),
            "total_posts": report_data.get("total_posts", 0),
            "total_engagement": report_data.get("total_engagement", 0),
            "top_platform": report_data.get("top_platform", "N/A"),
            "report_link": report_data.get("report_link")
        }
        html_content = self.render_template("monthly_report.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"📊 Your Monthly Report - {context['month']}",
            html_content=html_content
        )
    
    async def send_payment_failed(self, user_email: str, amount: float, currency: str):
        """Send payment failed notification"""
        context = {
            "amount": amount,
            "currency": currency,
            "retry_link": "https://yourdomain.com/billing"
        }
        html_content = self.render_template("payment_failed.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject="⚠️ Payment Failed - Action Required",
            html_content=html_content
        )
    
    async def send_account_reconnect(self, user_email: str, platform: str):
        """Send account reconnection required notification"""
        context = {
            "platform": platform,
            "reconnect_link": f"https://yourdomain.com/integrations/{platform}"
        }
        html_content = self.render_template("account_reconnect_required.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"🔗 {platform} Account Needs Reconnection",
            html_content=html_content
        )
    
    async def send_trial_expiring(self, user_email: str, days_left: int):
        """Send trial expiring notification"""
        context = {
            "days_left": days_left,
            "upgrade_link": "https://yourdomain.com/pricing"
        }
        html_content = self.render_template("trial_expiring.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"⏰ Trial expires in {days_left} days",
            html_content=html_content
        )
    
    async def send_campaign_completed(self, user_email: str, campaign_name: str, results: Dict):
        """Send campaign completion notification"""
        context = {
            "campaign_name": campaign_name,
            "impressions": results.get("impressions", 0),
            "clicks": results.get("clicks", 0),
            "conversions": results.get("conversions", 0),
            "cost": results.get("cost", 0)
        }
        html_content = self.render_template("campaign_completed.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"📈 Campaign '{campaign_name}' Completed",
            html_content=html_content
        )
    
    async def send_budget_alert(self, user_email: str, campaign_name: str, budget_used: float, budget_limit: float):
        """Send budget alert notification"""
        context = {
            "campaign_name": campaign_name,
            "budget_used": budget_used,
            "budget_limit": budget_limit,
            "percentage_used": (budget_used / budget_limit) * 100
        }
        html_content = self.render_template("budget_alert.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"💰 Budget Alert: {campaign_name}",
            html_content=html_content
        )
