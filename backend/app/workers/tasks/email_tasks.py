from celery import Task
from app.workers.celery_app import celery_app
from app.services.email_service import EmailService
import logging

logger = logging.getLogger(__name__)

class EmailTask(Task):
    """Base task for email operations"""
    
    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Email task {task_id} completed successfully")
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Email task {task_id} failed: {exc}")

@celery_app.task(base=EmailTask)
def send_email_async(email_type: str, to_email: str, context: dict):
    """Send email asynchronously via Celery"""
    email_service = EmailService()
    
    try:
        if email_type == "welcome":
            await email_service.send_welcome_email(
                to_email, 
                context["user_name"], 
                context["activation_link"]
            )
        elif email_type == "password_reset":
            await email_service.send_password_reset(
                to_email, 
                context["reset_link"]
            )
        elif email_type == "post_success":
            await email_service.send_post_success(
                to_email, 
                context["post_title"], 
                context["platform"]
            )
        elif email_type == "post_failed":
            await email_service.send_post_failed(
                to_email, 
                context["post_title"], 
                context["platform"], 
                context["error"]
            )
        elif email_type == "monthly_report":
            await email_service.send_monthly_report(
                to_email, 
                context["report_data"]
            )
        elif email_type == "payment_failed":
            await email_service.send_payment_failed(
                to_email, 
                context["amount"], 
                context["currency"]
            )
        elif email_type == "account_reconnect":
            await email_service.send_account_reconnect(
                to_email, 
                context["platform"]
            )
        elif email_type == "trial_expiring":
            await email_service.send_trial_expiring(
                to_email, 
                context["days_left"]
            )
        elif email_type == "campaign_completed":
            await email_service.send_campaign_completed(
                to_email, 
                context["campaign_name"], 
                context["results"]
            )
        elif email_type == "budget_alert":
            await email_service.send_budget_alert(
                to_email, 
                context["campaign_name"], 
                context["budget_used"], 
                context["budget_limit"]
            )
        else:
            logger.error(f"Unknown email type: {email_type}")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Email sending failed: {e}", exc_info=True)
        return False
