from src.database import SessionLocal
from src.services.community_health_service import CommunityHealthService



async def run_health_score_job():
    async with SessionLocal() as db:
        service = CommunityHealthService(db)
        await service.calculate_and_update_all()

