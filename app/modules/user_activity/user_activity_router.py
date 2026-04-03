from datetime import datetime
from typing import Annotated
import uuid
from pydantic import Field
from fastapi import Form, APIRouter, Query, UploadFile, HTTPException, Depends, Path

from app.models import ActivityType

from app.modules.user_activity.user_activity_service import UserActivityService
from app.schemas import CreateUserActivity, UserActivityPublic
from app.modules.organization.organization_service import organization_guard

service = UserActivityService()

user_activity_router = APIRouter(
    prefix="/organization/{org_id}/user_activity",
    tags=["UserActivity"],
)

@user_activity_router.get("/{id}", response_model=UserActivityPublic | None)
def get_user_activity_by_id(
    id: Annotated[str, Path(description="The id of user_activity")],
    organization=Depends(organization_guard)
):
    user_activity = service.findById(id, organization["id"])
    if not user_activity:
        raise HTTPException(status_code=404, detail="User activity not found")
    return user_activity

@user_activity_router.get("/user/{id}")
def get_user_activity_by_user_id(
    id: Annotated[str, Path(description="The user id of user in user_activity")],
    start_date: datetime | None = Query(None, description="Start date"),
    end_date: datetime | None = Query(None, description="End date"),
    organization=Depends(organization_guard)
):
    user_activities = service.getActivity(org_id=organization["id"], user_id=id, start_date=start_date, end_date=end_date)
    return user_activities


@user_activity_router.get("/", response_model=list[UserActivityPublic])
def get_user_activities(
    period: Annotated[str, Field(
        ...,
        pattern=r"^(0[1-9]|1[0-2])/[0-9]{4}$",
        description="Месяц и год в формате MM/YYYY"
    )],
    skip: int | None = None,
    limit: int | None = None,
    organization=Depends(organization_guard)
):
    return service.findAll(organization["id"], skip, limit)

@user_activity_router.post("/", response_model=UserActivityPublic)
async def create_user_activity(
    user_id: Annotated[
        uuid.UUID,
        Form(...),
        Field(examples=[uuid.uuid4()])
    ],
    type: Annotated[
        ActivityType,
        Form(...),
        Field(examples=[ActivityType.ENTRY])
    ],
    image: UploadFile,
    organization=Depends(organization_guard)
):
    return await service.create(
        CreateUserActivity(user_id=user_id, type=type),
        image,
        org_id=organization["id"]
    )

@user_activity_router.delete("/{id}", response_model=UserActivityPublic)
def delete_user_activity(
    id: Annotated[str, Path(description="The id of user activity")],
    organization=Depends(organization_guard)
):
    return service.deleteById(id=id, org_id=organization["id"])


@user_activity_router.get("/reports/monthly")
def get_monthly_report(org_id: Annotated[uuid.UUID, Path(description="The id of user activity")], year: int, month: int, organization=Depends(organization_guard)):
    return service.generate_monthly_report(org_id, year, month)

@user_activity_router.get("/monthly/export")
def export_monthly_report(
    org_id: Annotated[str, Path(description="The id of user activity")],
    year: int,
    month: int,
):
    return service.export_monthly_report(org_id, year, month)

@user_activity_router.get("/monthly/export-detailed")
def export_detailed_monthly_report(
    org_id: Annotated[str, Path(description="The id of organization")],
    year: int,
    month: int,
):
    return service.export_monthly_report(org_id, year, month)