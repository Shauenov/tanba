from sqlmodel import Session, select
from app.models import Report
from app.core.db import engine
from app.schemas import ReportPublic, UpdateReport, CreateReport


class ReportRepository:
    def create(self, data: CreateReport) -> ReportPublic:
        with Session(engine) as session:
            report = Report(**data.model_dump())
            session.add(report)
            session.commit()
            session.refresh(report)
            return ReportPublic.model_validate(report, from_attributes=True)

    def findById(self, id: str) -> ReportPublic | None:
        with Session(engine) as session:
            stmt = select(Report).where(Report.id == id)
            result = session.exec(stmt).first()
            if not result:
                return None
            return ReportPublic.model_validate(result, from_attributes=True)

    def findAll(self, skip: int | None = None, limit: int | None = None) -> list[ReportPublic]:
        with Session(engine) as session:
            stmt = select(Report)
            if skip:
                stmt = stmt.offset(skip)
            if limit:
                stmt = stmt.limit(limit)

            results = session.exec(stmt).all()
            return [ReportPublic.model_validate(r, from_attributes=True) for r in results]

    def updateById(self, id: str, data: UpdateReport) -> ReportPublic | None:
        with Session(engine) as session:
            stmt = select(Report).where(Report.id == id)
            org = session.exec(stmt).first()
            if not org:
                return None

            update_data = data.model_dump(exclude_unset=True)
            for key, value in update_data.items():
                setattr(org, key, value)

            session.add(org)
            session.commit()
            session.refresh(org)
            return ReportPublic.model_validate(org, from_attributes=True)

    def deleteById(self, id: str) -> ReportPublic | None:
        with Session(engine) as session:
            org = session.get(Report, id)
            if not org:
                return None
            session.delete(org)
            session.commit()
            return ReportPublic.model_validate(org, from_attributes=True)
