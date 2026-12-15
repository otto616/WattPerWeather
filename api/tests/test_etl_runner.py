import pytest

from app.clients.http import ExternalSourceError
from app.db.models import EtlRun
from app.etl import runner
from app.etl.result import EtlResult


@pytest.fixture
def factory(session):
    from sqlalchemy.orm import sessionmaker
    return sessionmaker(bind=session.get_bind(), expire_on_commit=False)


def test_start_run_creates_a_running_record(session):
    run = runner.start_run(session, "openmeteo", None)
    assert run.id and run.status == "running" and run.source == "openmeteo" and run.started_at


def test_same_request_key_returns_the_same_run(session):
    first = runner.start_run(session, "openmeteo", "key-1")
    again = runner.start_run(session, "openmeteo", "key-1")
    assert again.id == first.id
    assert session.query(EtlRun).count() == 1


def test_unknown_source_is_rejected(session):
    with pytest.raises(runner.UnknownSource):
        runner.start_run(session, "nope", None)


def test_successful_run_records_counts(session, factory, monkeypatch):
    monkeypatch.setitem(runner.SOURCES, "openmeteo", lambda s, c: EtlResult(fetched=5, stored=4))
    run = runner.start_run(session, "openmeteo", None)
    runner.execute_run(run.id, "openmeteo", factory)
    done = session.get(EtlRun, run.id)
    session.refresh(done)
    assert (done.status, done.fetched, done.stored, done.error) == ("success", 5, 4, None)
    assert done.finished_at is not None


def test_failed_etl_is_recorded_with_the_error(session, factory, monkeypatch):
    def boom(s, c):
        raise ExternalSourceError("HTTP 503 from open-meteo after 3 attempts")
    monkeypatch.setitem(runner.SOURCES, "openmeteo", boom)
    run = runner.start_run(session, "openmeteo", None)
    runner.execute_run(run.id, "openmeteo", factory)  # no ha de propagar l'error
    session.expire_all()
    done = session.get(EtlRun, run.id)
    assert done.status == "failed" and "503" in done.error and done.finished_at is not None


def test_partial_errors_are_kept_on_a_successful_run(session, factory, monkeypatch):
    monkeypatch.setitem(
        runner.SOURCES, "generalitat",
        lambda s, c: EtlResult(fetched=2, stored=1, errors=["windfarms: unknown county 'X'"]))
    run = runner.start_run(session, "generalitat", None)
    runner.execute_run(run.id, "generalitat", factory)
    session.expire_all()
    done = session.get(EtlRun, run.id)
    assert done.status == "success" and "unknown county" in done.error


def test_unexpected_exception_also_marks_the_run_failed(session, factory, monkeypatch):
    def bug(s, c):
        raise ValueError("bug")
    monkeypatch.setitem(runner.SOURCES, "openmeteo", bug)
    run = runner.start_run(session, "openmeteo", None)
    runner.execute_run(run.id, "openmeteo", factory)
    session.expire_all()
    assert session.get(EtlRun, run.id).status == "failed"


def test_scheduler_has_a_job_per_source():
    from app.etl.scheduler import build_scheduler
    ids = {job.id for job in build_scheduler().get_jobs()}
    assert {"etl-openmeteo", "etl-generalitat"} <= ids


def test_runs_left_running_by_a_restart_are_marked_failed(session):
    stale = runner.start_run(session, "openmeteo", None)
    done = runner.start_run(session, "generalitat", None)
    done.status = "success"
    session.commit()

    assert runner.fail_interrupted_runs(session) == 1

    session.expire_all()
    assert session.get(EtlRun, stale.id).status == "failed"
    assert "interrupted" in session.get(EtlRun, stale.id).error
    assert session.get(EtlRun, stale.id).finished_at is not None
    assert session.get(EtlRun, done.id).status == "success"  # no es toca


def test_the_scheduled_job_creates_and_executes_a_run(session, factory, monkeypatch):
    from app.etl import scheduler
    monkeypatch.setattr(scheduler, "get_sessionmaker", lambda: factory)
    monkeypatch.setitem(runner.SOURCES, "openmeteo", lambda s, c: EtlResult(fetched=2, stored=2))

    scheduler._scheduled("openmeteo")

    session.expire_all()
    run = session.query(EtlRun).one()
    assert (run.source, run.status, run.stored) == ("openmeteo", "success", 2)


def test_the_scheduler_really_fires_its_jobs(session, factory, monkeypatch):
    import asyncio
    from app.etl import scheduler
    monkeypatch.setattr(scheduler, "get_sessionmaker", lambda: factory)
    monkeypatch.setitem(runner.SOURCES, "openmeteo", lambda s, c: EtlResult(fetched=1, stored=1))

    async def scenario():
        sched = scheduler.build_scheduler()
        sched.start()
        sched.reschedule_job("etl-openmeteo", trigger="interval", seconds=1)
        await asyncio.sleep(2.5)
        sched.shutdown(wait=False)

    asyncio.run(scenario())
    session.expire_all()
    assert session.query(EtlRun).filter_by(source="openmeteo", status="success").count() >= 1
