from sqlmodel import Session, select
from app.core.db import engine
from app.models import Organization
from app.schemas import OrganizationPublic, UpdateOrganization

class OrganizationRepository():
  def create(self, data: Organization) -> OrganizationPublic:
    with Session(engine) as session:
        session.add(data)
        session.commit()
        session.refresh(data)
        return OrganizationPublic.model_validate(data)
  
  def findById(self, id: str | None) -> OrganizationPublic | None:
    with Session(engine) as session:
        stmt = select(Organization).where(Organization.id == id)
        result = session.exec(stmt).first()
        if not result:
           return None 
        return OrganizationPublic.model_validate(result)

  def findOne(self, id: str | None = None, number: str | None = None, name: str | None = None) -> Organization | None:
    with Session(engine) as session:
        if id:
          stmt = select(Organization).where(Organization.id == id)
        elif number:
          stmt = select(Organization).where(Organization.number == number)
        elif name:
          stmt = select(Organization).where(Organization.name == name)
        else:
          return None
        result = session.exec(stmt).first()
        if not result:
           return None 
        return Organization.model_validate(result)

  def findAll(self, skip: int | None = None, limit: int | None = None) -> list[OrganizationPublic]:
    with Session(engine) as session:
        stmt = select(Organization)
        results = session.exec(stmt).all()
        return [OrganizationPublic.model_validate(org) for org in results]
    
  def updateById(self, id: str, data: UpdateOrganization) -> OrganizationPublic:
    with Session(engine) as session:
        stmt = select(Organization).where(Organization.id == id)
        org = session.exec(stmt).one()
        
        update_data = data.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(org, key, value)

        session.add(org)
        session.commit()
        session.refresh(org)
        return OrganizationPublic.model_validate(org)
  
  def deleteById(self, id: str) -> OrganizationPublic | None:
    with Session(engine) as session:
      org = session.get(Organization, id)
      if not org:
         return None
      session.delete(org)
      session.commit()
      return OrganizationPublic.model_validate(org)

