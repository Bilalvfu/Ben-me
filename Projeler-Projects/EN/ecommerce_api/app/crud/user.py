from app.schemas.user import UserCreate
from app.security import get_password_hash
from app.models import User
from sqlalchemy.orm import Session


def get_user_by_email(db: Session, email: str):
  normalized_email = email.strip().lower()
  return db.query(User).filter(User.email == normalized_email).first()


def create_user(db: Session, user: UserCreate):
  hashed_password = get_password_hash(user.password)
  db_user = User(email=user.email.strip().lower(), hashed_password=hashed_password)
  db.add(db_user)
  db.commit()
  db.refresh(db_user)
  return db_user
