"""Encrypted, expiring snapshots for a single analysis-worker process.

Execution remains in the existing thread pool. On restart, completed jobs
can be read and unfinished jobs are marked interrupted, never silently rerun.
"""

import time
from dataclasses import replace

from cryptography.fernet import Fernet, InvalidToken
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.analysis_jobs import AnalysisJob, JobNotFound
from app.database import AnalysisJobRecord

_adapter = TypeAdapter(AnalysisJob)


class AnalysisJobStore:
    def __init__(self, engine: Engine, fernet: Fernet):
        self.engine = engine
        self.fernet = fernet

    def save(self, job: AnalysisJob, expires_at: float) -> None:
        with Session(self.engine) as session:
            session.merge(AnalysisJobRecord(
                id=job.id,
                resume_id=job.resume_id,
                status=job.status,
                expires_at=expires_at,
                payload=self.fernet.encrypt(_adapter.dump_json(job)),
            ))
            session.commit()

    def get(self, job_id: str) -> AnalysisJob:
        with Session(self.engine) as session:
            row = session.get(AnalysisJobRecord, job_id)
            if row is None:
                raise JobNotFound(job_id)
            if row.expires_at <= time.time():
                session.delete(row)
                session.commit()
                raise JobNotFound(job_id)
            try:
                return _adapter.validate_json(self.fernet.decrypt(row.payload))
            except (InvalidToken, ValidationError):
                # Never expose unreadable content or the encryption exception.
                raise JobNotFound(job_id) from None

    def delete(self, job_id: str) -> None:
        with Session(self.engine) as session:
            session.execute(delete(AnalysisJobRecord).where(AnalysisJobRecord.id == job_id))
            session.commit()

    def purge_expired(self) -> None:
        with Session(self.engine) as session:
            session.execute(delete(AnalysisJobRecord).where(
                AnalysisJobRecord.expires_at <= time.time()
            ))
            session.commit()

    def recover(self) -> None:
        """Called once when this server process first initializes its worker."""
        self.purge_expired()
        with Session(self.engine) as session:
            rows = session.scalars(select(AnalysisJobRecord).where(
                AnalysisJobRecord.status == "running"
            )).all()
            for row in rows:
                try:
                    job = _adapter.validate_json(self.fernet.decrypt(row.payload))
                except (InvalidToken, ValidationError):
                    session.delete(row)
                    continue
                job = replace(
                    job, status="failed", result=None,
                    steps=tuple(replace(step, status="cancelled")
                                if step.status in ("pending", "running") else step
                                for step in job.steps),
                    error_code="analysis_interrupted",
                    error_message="The server restarted before analysis finished. Please try again.",
                )
                row.status = job.status
                row.payload = self.fernet.encrypt(_adapter.dump_json(job))
            session.commit()
