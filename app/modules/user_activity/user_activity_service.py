import calendar
import uuid
import tempfile
from collections import defaultdict
from datetime import datetime, timedelta
from fastapi import HTTPException, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse
import openpyxl
from app.models import ActivityType, UserActivity
from app.core.logger import logger
from app.core.config import settings
from app.core.s3 import MinioService
from app.modules.user.user_service import UserService
from app.schemas import CreateUserActivity, UserActivityPublic
from app.modules.user_activity.user_activity_repository import UserActivityRepository

class UserActivityService():
  def __init__(self):
    self.minio = MinioService()
    self.repo = UserActivityRepository()
    self.userService = UserService()

  async def create(self, data: CreateUserActivity, image: UploadFile, org_id: str) -> UserActivityPublic:
    try:
      self.userService.findById(id=data.user_id, org_id=org_id)

      with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp_path = tmp.name
        tmp.write(await image.read())
      file_key = f"{uuid.uuid4()}.jpg"
      self.minio.upload_file(file_key, tmp_path, settings.AWS_S3_BUCKET_NAME)

      return self.repo.create(UserActivity(user_id=data.user_id, type=data.type))
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500)
  
  def findById(self, id: str, org_id: int) -> UserActivityPublic | None:
    try:
      user_activity = self.repo.findById(id, org_id)
      if not user_activity:
        raise HTTPException(status_code=404)
      return user_activity
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500)

  def findAll(self, org_id: int, skip: int | None = None, limit: int | None = None, user_id: str | None = None, start_date: datetime | None = None, end_date: datetime | None = None) -> list[UserActivityPublic]:
    try:
      return self.repo.findAll(org_id=org_id, skip=skip, limit=limit, user_id=user_id, start_date=start_date, end_date=end_date)
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500)
  
  def getActivity(
      self,
      org_id: int,
      skip: int | None = None,
      limit: int | None = None,
      user_id: str | None = None,
      start_date: datetime | None = None,
      end_date: datetime | None = None
    ):
    try:
      user = self.userService.findById(user_id, org_id)
      activities = self.repo.findAll(org_id=org_id, skip=skip, limit=limit, user_id=user_id, start_date=start_date, end_date=end_date)

      acts_sorted = sorted(activities, key=lambda a: a.created_at)

      intervals = []
      entry_time = None

      for act in acts_sorted:
        if act.type == ActivityType.ENTRY:
            if entry_time:
                intervals.append({
                    "entry": entry_time,
                    "exit": None,
                    "duration_hours": None
                })
            entry_time = act.created_at
        elif act.type == ActivityType.EXIT:
          if entry_time:
            intervals.append({
                "entry": entry_time,
                "exit": act.created_at,
                "duration_hours": round((act.created_at - entry_time).total_seconds() / 3600, 2)
            })
            entry_time = None
          else:
            intervals.append({
                "entry": None,
                "exit": act.created_at,
                "duration_hours": None
            })

      if entry_time:
          intervals.append({
              "entry": entry_time,
              "exit": None,
              "duration_hours": None
          })

      data = {
        "user": user.model_dump(),
        "activity": intervals
      }
      return jsonable_encoder(data)
    except HTTPException:
      raise
    except Exception as e:
      logger.error("error %s", e)
      raise HTTPException(status_code=500)


  def deleteById(self, id: str, org_id: str) -> UserActivityPublic | None:
    try:
      user_activity = self.findById(id, org_id=org_id)
      if not user_activity:
        raise HTTPException(status_code=404)
      return self.repo.deleteById(id)
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("%s", e)
      raise HTTPException(status_code=500)
  
  def generate_monthly_report(self, org_id: int, year: int, month: int):
        month_start = datetime(year, month, 1)
        _, last_day = calendar.monthrange(year, month)
        next_month = datetime(year, month, last_day) + timedelta(days=1)

        total_days_norm = sum(
            1 for day in range(1, last_day + 1)
            if datetime(year, month, day).weekday() < 5
        )
        total_hours_norm = total_days_norm * 8

        users = self.userService.findAll(org_id)
        employees_report = []

        for user in users:
            records = self.repo.findAll(
                org_id=org_id,
                user_id=user.id,
                start_date=month_start,
                end_date=next_month
            )

            days_data = defaultdict(list)
            for r in records:
                days_data[r.created_at.date()].append(r)

            total_hours = 0
            total_days = 0

            for _, acts in days_data.items():
                acts.sort(key=lambda x: x.created_at)
                entry_time = None
                day_hours = 0

                for act in acts:
                    if act.type == ActivityType.ENTRY:
                        entry_time = act.created_at
                    elif act.type == ActivityType.EXIT and entry_time:
                        day_hours += (act.created_at - entry_time).total_seconds() / 3600
                        entry_time = None

                if day_hours > 0:
                    total_days += 1
                    total_hours += day_hours

            employees_report.append({
                "name": user.name,
                "hours": round(total_hours, 2),
                "hours_delta": round(total_hours - total_hours_norm, 2),
                "days": total_days,
                "days_delta": total_days - total_days_norm,
            })

        return {
            "month": f"{year}-{month:02d}",
            "total_hours": total_hours_norm,
            "total_days": total_days_norm,
            "users": employees_report
        }
  
  def export_monthly_report(self, org_id: int, year: int, month: int):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Report"
    report = self.generate_monthly_report(org_id, year, month)
    ws.append(["Name", "Hours", "Δ Hours", "Days", "Δ Days"])

    for emp in report["users"]:
        ws.append([emp["name"], emp["hours"], emp["hours_delta"], emp["days"], emp["days_delta"]])

    wb.save(tmp.name)
    
    return FileResponse(tmp.name, filename=f"report_{report['month']}.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
  
  def export_detailed_monthly_report(self, org_id: int, year: int, month: int):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Report"
    report = self.generate_monthly_report(org_id, year, month)
    ws.append(["Name", "Hours", "Δ Hours", "Days", "Δ Days"])

    for emp in report["users"]:
        ws.append([emp["name"], emp["hours"], emp["hours_delta"], emp["days"], emp["days_delta"]])

    wb.save(tmp.name)
    
    return FileResponse(tmp.name, filename=f"report_{report['month']}.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")