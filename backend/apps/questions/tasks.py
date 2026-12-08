from celery import shared_task
from .services import run_question_generation


@shared_task(bind=True, max_retries=2)
def generate_questions_task(self, request_id: str):
    run_question_generation(request_id)
