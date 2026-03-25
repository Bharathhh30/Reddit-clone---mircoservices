from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import hash_password
from src.models.user import User
from src.repositories.user import UserRepository
from src.schemas.user import UserCreate, UserUpdate

class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)

    async def get_by_id(self, user_id: str) -> User:
        user_id_check = await self.user_repo.get_by_id(user_id)
        if not user_id_check:
            raise HTTPException(status_code=404, detail="id not found")
        return user_id_check

    async def get_by_email(self, email: str) -> User:
        user_email_check =  await self.user_repo.get_by_email(email)
        if not user_email_check:
            raise HTTPException(status_code=404, detail="email not found")
        return user_email_check
    
    async def get_by_username(self, username: str) -> User:
        user_username_check = await self.user_repo.get_by_username(username)
        if not user_username_check:
            raise HTTPException(status_code=404, detail="username not found")
        return user_username_check

        

    async def create_user(self, user: UserCreate) -> User:
        existing = await self.user_repo.get_by_email(user.email)
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        existing_username = await self.user_repo.get_by_username(user.username)
        if existing_username:
            raise HTTPException(status_code=400, detail="Username already taken")
        
        hashed_password = hash_password(user.password)

        result = await self.user_repo.create_user(user, hashed_password)
        return result
    
    async def update_user(self, user_id:str, update: UserUpdate) -> User:
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        if update.password:
            update.password = hash_password(update.password)
        return await self.user_repo.update_user(user_id, update)

    async def delete_user(self, user_id: str) -> bool:
        await self.get_by_id(user_id)
        return await self.user_repo.delete_user(user_id)


    async def get_all_users(self):
       return await self.user_repo.get_all_users()

