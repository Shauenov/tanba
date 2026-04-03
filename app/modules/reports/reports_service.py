from fastapi import HTTPException
from app.core.logger import logger
from app.schemas import CreateReport, UpdateReport, ReportPublic
from app.modules.reports.reports_repository import ReportRepository

class ReportService():
  def __init__(self):
    self.repo = ReportRepository()

  def create(self, data: CreateReport) -> ReportPublic:
    try:
      return self.repo.create(data)
    except Exception as e:
      logger.error("error %s", e)

  def findById(self, id: str) -> ReportPublic | None:
    try:
      report = self.repo.findById(id)
      if not report:
        raise HTTPException(status_code=404, detail="Report not found")
      return report
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("error %s", e)

  def findAll(self, skip: int | None = None, limit: int | None = None) -> list[ReportPublic]:
    try:
      return self.repo.findAll(skip, limit)
    except Exception as e:
      logger.error("error %s", e)

  def updateById(self, id: str, data: UpdateReport) -> ReportPublic:
    try:
      report = self.findById(id)
      if not report:
        raise HTTPException(status_code=404, detail="Report not found")
      return self.repo.updateById(id, data)
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("%s", e)

  def deleteById(self, id: str) -> ReportPublic | None:
    try:
      report = self.findById(id)
      if not report:
        raise HTTPException(status_code=404, detail="Report not found")
      return self.repo.deleteById(id)
    except HTTPException as e:
      raise e
    except Exception as e:
      logger.error("%s", e)