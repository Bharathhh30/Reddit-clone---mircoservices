
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from src.jobs.token_cleanup_job import run_token_cleanup_job
from src.jobs.health_score_job import run_health_score_job
from src.jobs.refresh_token_cleanup_job import run_refresh_token_cleanup_job

scheduler = AsyncIOScheduler()

def start_scheduler():
    scheduler.add_job(run_health_score_job, "interval", hours= 24)
    scheduler.add_job(run_token_cleanup_job, "interval", hours = 24)
    scheduler.add_job(run_refresh_token_cleanup_job, "interval", hours=24)
    scheduler.start()


def stop_scheduler():
    scheduler.shutdown()