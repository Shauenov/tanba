from fastapi import APIRouter, HTTPException
from app.schemas import CreateOrganization, UpdateOrganization, OrganizationPublic
from app.modules.organization.organization_service import OrganizationService

service = OrganizationService()
org_router = APIRouter(prefix="/organization", tags=["Organization"])

@org_router.get('/{id}', response_model=OrganizationPublic | None)
def get_organization_by_id(id: str):
  org = service.findById(id)
  if not org:
    raise HTTPException(status_code=404, detail="Organization not found")
  return org

@org_router.get('/', response_model=list[OrganizationPublic])
def get_organizations(skip: int | None = None, limit: int | None = None):
  return service.findAll()

@org_router.post('/', response_model=OrganizationPublic)
def create_organization(data: CreateOrganization) -> OrganizationPublic:
  return service.create(data)

@org_router.delete('/{id}', response_model=OrganizationPublic)
def delete_organization(id: str):
  return service.deleteById(id)

@org_router.patch('/{id}', response_model=OrganizationPublic)
def update_organization(id: str, data: UpdateOrganization):
  return service.updateById(id, data)
