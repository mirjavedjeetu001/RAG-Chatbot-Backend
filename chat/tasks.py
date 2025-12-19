import logging
from datetime import timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from django.conf import settings
from django.utils import timezone

from .models import ChatMessage, ChatSession

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone=str(timezone.get_current_timezone()))


def cleanup_old_history():
    cutoff = timezone.now() - timedelta(days=getattr(settings, 'CHAT_HISTORY_RETENTION_DAYS', 30))
    old_sessions = ChatSession.objects.filter(created_at__lt=cutoff)
    session_ids = list(old_sessions.values_list('id', flat=True))
    ChatMessage.objects.filter(session_id__in=session_ids).delete()
    deleted, _ = old_sessions.delete()
    logger.info("Cleanup job removed %s sessions", deleted)


def send_verification_email(user_id: int, email: str):
    # Placeholder for real email integration
    logger.info("Sending verification email to %s (user id=%s)", email, user_id)


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.start()
    if not scheduler.get_job('cleanup_old_history'):
        scheduler.add_job(cleanup_old_history, 'interval', days=1, id='cleanup_old_history')


def schedule_verification_email(user_id: int, email: str) -> None:
    start_scheduler()
    run_time = timezone.now() + timedelta(seconds=getattr(settings, 'EMAIL_VERIFICATION_DELAY_SECONDS', 5))
    job_id = f"verify-{user_id}-{run_time.timestamp()}"
    scheduler.add_job(send_verification_email, 'date', run_date=run_time, args=[user_id, email], id=job_id)