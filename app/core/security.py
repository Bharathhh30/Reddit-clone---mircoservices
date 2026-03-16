

from passlib.context import CryptContext


bcrypt_context = CryptContext(schemes=['bcrypt'], deprecated="auto")

def hash_password(password: str) -> str:
    hashed_password = bcrypt_context.hash(password)
    return hashed_password

def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt_context.verify(password, hashed_password)