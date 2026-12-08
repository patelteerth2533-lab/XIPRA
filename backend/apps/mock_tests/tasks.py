from celery import shared_task
from .services import evaluate_written_attempt


@shared_task(bind=True, max_retries=2)
def evaluate_written_attempt_task(self, attempt_id: str):
    evaluate_written_attempt(attempt_id)
