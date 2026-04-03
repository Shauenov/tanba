from datetime import datetime, UTC, timedelta
from app.models import User, UserActivity
from app.core.db import engine
from sqlmodel import Session, select
from app.schemas import CreateUserActivity, UserActivityPublic

class UserActivityRepository():
  def create(self, data: CreateUserActivity) -> UserActivityPublic:
    with Session(engine) as session:
        session.add(data)
        session.commit()
        session.refresh(data)
        return UserActivityPublic.model_validate(data)

  def findById(self, id: str, org_id: int) -> UserActivityPublic | None:
    with Session(engine) as session:
        stmt = select(UserActivity).join(User).where(User.organization_id == org_id).where(UserActivity.id == id)
        result = session.exec(stmt).first()
        if not result:
           return None 
        return UserActivityPublic.model_validate(result)

  def findAll(
        self,
        org_id: int,
        skip: int | None = None,
        limit: int | None = None,
        user_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None
    ) -> list[UserActivityPublic]:
    with Session(engine) as session:
        stmt = select(UserActivity).join(UserActivity.user).where(User.organization_id == org_id)
        if start_date:
            stmt = stmt.where(UserActivity.created_at >= start_date)
        if end_date:
            stmt = stmt.where(UserActivity.created_at <= end_date)
        if not start_date and not end_date:
            stmt = stmt.where(UserActivity.created_at >= datetime.now(UTC) - timedelta(days=3))
        if user_id:
           stmt = stmt.where(User.id == user_id)
        results = session.exec(stmt).all()
        return [UserActivityPublic.model_validate(org) for org in results]

  def deleteById(self, id: str) -> UserActivityPublic | None:
    with Session(engine) as session:
      org = session.get(UserActivity, id)
      if not org:
         return None
      result = UserActivityPublic.model_validate(org)
      
      session.delete(org)
      session.commit()

      return result