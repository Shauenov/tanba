from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Path
from app.modules.organization.organization_service import organization_guard
from app.schemas import CreateReport, UpdateReport, ReportPublic
from app.modules.reports.reports_service import ReportService

service = ReportService()
report_router = APIRouter(prefix="/organization/{org_id}/report", tags=["Report"])

@report_router.get('/{id}', response_model=ReportPublic | None)
def get_report_by_id(id: Annotated[UUID, Path(description='The id of report')], org=Depends(organization_guard)):
  report = service.findById(str(id))
  if not report:
    raise HTTPException(status_code=404, detail="Report not found")
  return report

@report_router.get('/')
def get_reports(skip: int | None = None, limit: int | None = None, org=Depends(organization_guard)):
  return service.findAll()

@report_router.post('/', response_model=ReportPublic)
def create_report(data: CreateReport, org=Depends(organization_guard)) -> ReportPublic:
  return service.create(data)

@report_router.delete('/{id}', response_model=ReportPublic)
def delete_report(id: Annotated[UUID, Path(description='The id of report')], org=Depends(organization_guard)):
  return service.deleteById(str(id))

@report_router.patch('/{id}', response_model=ReportPublic)
def update_report(id: Annotated[UUID, Path(description='The id of report')], data: UpdateReport, org=Depends(organization_guard)):
  return service.updateById(str(id), data)