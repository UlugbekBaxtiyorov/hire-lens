import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from docx import Document
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analyses import job_out
from app.analysis_jobs import AnalysisError, AnalysisJob, AnalysisJobs, JobNotFound, Step, get_jobs
from app.analysis_store import AnalysisJobStore
from app.database import AnalysisJobRecord
from app.extraction import extract_text
from app.main import app


@pytest.fixture
def cipher():
    return Fernet(Fernet.generate_key())


@pytest.fixture
def sample():
    document = Document()
    for line in ['Synthetic Candidate', 'test@example.com', 'Skills', 'Python, SQL']:
        document.add_paragraph(line)
    stream = io.BytesIO()
    document.save(stream)
    data = stream.getvalue()
    return data, 'docx', extract_text(data, 'docx')


def test_completed_result_survives_a_new_registry_and_is_encrypted(db_engine, cipher, sample):
    jobs = AnalysisJobs(store=AnalysisJobStore(db_engine, cipher))
    try:
        done = jobs.wait(jobs.start('a' * 32, lambda: sample, 'Python SQL Rust').id, 10)
        assert done.status == 'done'
    finally:
        jobs.shutdown()
    restored = AnalysisJobs(store=AnalysisJobStore(db_engine, cipher))
    try:
        assert job_out(restored.get(done.id)) == job_out(done)
        with Session(db_engine) as session:
            row = session.get(AnalysisJobRecord, done.id)
            assert b'test@example.com' not in row.payload
            assert b'Python' not in row.payload
            assert b'test@example.com' in cipher.decrypt(row.payload)
    finally:
        restored.shutdown()


def test_completed_result_survives_a_separate_python_process(db_engine, sample):
    key = Fernet.generate_key()
    jobs = AnalysisJobs(store=AnalysisJobStore(db_engine, Fernet(key)))
    try:
        done = jobs.wait(jobs.start('a' * 32, lambda: sample).id, 10)
    finally:
        jobs.shutdown()
    result = subprocess.run(
        [sys.executable, '-c', '''
import json, os
from app.analysis_jobs import get_jobs
from app.analyses import job_out
jobs = get_jobs()
print(job_out(jobs.get(os.environ['TEST_JOB_ID'])).model_dump_json())
jobs.shutdown()
'''],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, 'HIRELENS_DATABASE_URL': str(db_engine.url),
             'HIRELENS_ENCRYPTION_KEY': key.decode(), 'TEST_JOB_ID': done.id},
        capture_output=True, text=True, check=True,
    )
    assert json.loads(result.stdout) == job_out(done).model_dump(mode='json')


def test_restart_marks_running_work_interrupted_without_losing_completed_steps(db_engine, cipher):
    store = AnalysisJobStore(db_engine, cipher)
    job = AnalysisJob('a' * 32, 'b' * 32, 'running', (
        Step('parsing', 'Read', 'done', 10), Step('scoring', 'Score', 'running'),
    ))
    store.save(job, time.time() + 60)
    jobs = AnalysisJobs(store=store)
    try:
        restored = jobs.get(job.id)
        assert restored.status == 'failed'
        assert restored.error_code == 'analysis_interrupted'
        assert [step.status for step in restored.steps] == ['done', 'cancelled']
        assert restored.result is None
    finally:
        jobs.shutdown()


def test_expired_records_are_deleted_and_not_resurrected(db_engine, cipher):
    store = AnalysisJobStore(db_engine, cipher)
    job = AnalysisJob('a' * 32, 'b' * 32, 'done', ())
    store.save(job, time.time() - 1)
    jobs = AnalysisJobs(store=store)
    try:
        with pytest.raises(JobNotFound):
            jobs.get(job.id)
        with Session(db_engine) as session:
            assert session.scalars(select(AnalysisJobRecord)).all() == []
    finally:
        jobs.shutdown()


def test_unreadable_encrypted_snapshot_is_not_returned(db_engine, cipher):
    AnalysisJobStore(db_engine, cipher).save(
        AnalysisJob('a' * 32, 'b' * 32, 'done', ()), time.time() + 60,
    )
    with pytest.raises(JobNotFound):
        AnalysisJobStore(db_engine, Fernet(Fernet.generate_key())).get('a' * 32)


def test_failed_job_error_survives_restart(db_engine, cipher):
    store = AnalysisJobStore(db_engine, cipher)
    jobs = AnalysisJobs(store=store)
    def unreadable():
        raise AnalysisError('resume_unreadable', 'No readable text.')
    try:
        failed = jobs.wait(jobs.start('a' * 32, unreadable).id, 10)
    finally:
        jobs.shutdown()
    restored = AnalysisJobs(store=store)
    try:
        assert restored.get(failed.id) == failed
    finally:
        restored.shutdown()


def test_deleted_resume_makes_saved_result_unavailable(client, storage, db_engine, cipher, sample):
    stored = storage.save(sample[0], 'docx')
    store = AnalysisJobStore(db_engine, cipher)
    jobs = AnalysisJobs(store=store)
    app.dependency_overrides[get_jobs] = lambda: jobs
    try:
        done = jobs.wait(jobs.start(stored.id, lambda: sample).id, 10)
        assert client.get(f'/api/analyses/{done.id}').status_code == 200
        stored.path.unlink()
        assert client.get(f'/api/analyses/{done.id}').status_code == 404
        with pytest.raises(JobNotFound):
            store.get(done.id)
    finally:
        jobs.shutdown()


def test_local_encryption_key_survives_restart(tmp_path):
    backend = Path(__file__).resolve().parents[1]
    env = {**os.environ, 'HIRELENS_STORAGE_DIR': str(tmp_path)}
    env.pop('HIRELENS_ENCRYPTION_KEY', None)
    subprocess.run([sys.executable, '-c', '''
from app.config import get_fernet, STORAGE_DIR
(STORAGE_DIR / 'example.enc').write_bytes(get_fernet().encrypt(b'synthetic test'))
'''], cwd=backend, env=env, check=True)
    subprocess.run([sys.executable, '-c', '''
from app.config import get_fernet, STORAGE_DIR
assert get_fernet().decrypt((STORAGE_DIR / 'example.enc').read_bytes()) == b'synthetic test'
'''], cwd=backend, env=env, check=True)
    assert (tmp_path / '.encryption.key').stat().st_mode & 0o777 == 0o600
