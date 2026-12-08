from celery import shared_task
from .services import process_resume_analysis


@shared_task(bind=True, max_retries=2)
def analyze_resume_task(self, resume_id: str):
    process_resume_analysis(resume_id)
