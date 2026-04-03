from uuid import UUID
from fastapi import Depends, HTTPException, Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.logger import logger
from .organization_repository import OrganizationRepository

from app.models import Organization
from app.core.security import decode_token, get_hashed_password
from app.schemas import OrganizationPublic, CreateOrganization, UpdateOrganization

security = HTTPBearer()
def organization_guard(org_id: UUID=Path(..., description="The id of organization"), credentials: HTTPAuthorizationCredentials = Depends(security)):
  token = credentials.credentials
  user = decode_token(token)
  if not user:
    raise HTTPException(status_code=401)
  if str(user["id"]) != str(org_id):
      raise HTTPException(status_code=403, detail="User has no access to this organization")
  return user

class OrganizationService():
  def __init__(self):
    self.repo = OrganizationRepository()

  def create(self, data: CreateOrganization) -> OrganizationPublic:
    try:
      org = self.findOne(number=data.number)
      if org:
        raise HTTPException(status_code=400, detail="Organization with such number already exists")
      org = self.findOne(name=data.name)
      if org:
        raise HTTPException(status_code=400, detail="Organization with such name already exists")
      hashed_pwd = get_hashed_password(data.password)
      org = Organization(name=data.name, fullname=data.fullname, password=hashed_pwd, number=data.number)
      return self.repo.create(org)
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500)
  
  def findById(self, id: str) -> OrganizationPublic | None:
    try:
      org = self.repo.findById(id)
      if not org:
        raise HTTPException(status_code=404)
      return org
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500)


  def findOne(self, id: str | None = None, number: str | None = None, name: str | None = None) -> Organization | None:
    try:
      org = self.repo.findOne(id, number, name)
      if not org:
        return None
      return Organization.model_validate(org)
    except Exception as e:
      logger.error("organization fine error %s", e)
      raise HTTPException(status_code=500)

  def findAll(self, skip: int | None = None, limit: int | None = None) -> list[OrganizationPublic]:
    try:
      return self.repo.findAll(skip, limit)
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500)
  
  def updateById(self, id: str, data: UpdateOrganization) -> OrganizationPublic:
    try:
      org = self.findById(id)
      if not org:
        raise HTTPException(status_code=404)
      return self.repo.updateById(id, data)
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("%s", e)
      raise HTTPException(status_code=500)
  
  def deleteById(self, id: str) -> OrganizationPublic | None:
    try:
      org = self.findById(id)
      if not org:
        raise HTTPException(status_code=404)
      return self.repo.deleteById(id)
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("%s", e)
      raise HTTPException(status_code=500)

