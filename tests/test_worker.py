"""The optional worker ticks the queue and only one instance holds the lock."""

import time

from company_os.engine import create_task
from company_os.worker import Worker


def _queue(db, title: str):
    task = create_task(
        db,
        title=title,
        action_type="docs",
        assignee_id="coo",
        created_by="owner",
        payload={"script": {"action": "complete", "summary": "feito pelo laço simulado"}},
    )
    db.commit()
    return task


def _wait_status(db, task, status: str, seconds: float = 5.0) -> str:
    deadline = time.time() + seconds
    while time.time() < deadline:
        db.expire_all()
        current = db.get(type(task), task.id)
        if current is not None and current.status == status:
            return current.summary
        time.sleep(0.05)
    db.expire_all()
    current = db.get(type(task), task.id)
    return "" if current is None else current.status


def test_worker_processes_a_queued_task(db):
    task = _queue(db, "Processar no laço")
    worker = Worker(interval=0.05)
    worker.start()
    try:
        assert worker.wait_until_ready(2)
        assert worker.holds_lock is True
        summary = _wait_status(db, task, "completed")
        assert summary.startswith("[SIMULADO]")
        assert "feito pelo laço simulado" in summary
    finally:
        worker.stop()
        assert worker._thread is not None
        assert worker._thread.is_alive() is False


def test_second_worker_does_not_drain_the_queue(db):
    first = Worker(interval=30)
    first.start()
    assert first.wait_until_ready(2)
    assert first.holds_lock is True
    second = Worker(interval=0.05)
    second.start()
    try:
        assert second.wait_until_ready(2)
        assert second.holds_lock is False
        # Let the first worker finish the empty tick it started after taking the lock.
        time.sleep(0.3)
        task = _queue(db, "Não deve sair com dois laços")
        time.sleep(0.4)
        db.expire_all()
        current = db.get(type(task), task.id)
        assert current.status == "queued"
    finally:
        second.stop()
        first.stop()


def test_stop_releases_the_lock_for_the_next_worker(db):
    first = Worker(interval=30)
    first.start()
    assert first.wait_until_ready(2)
    first.stop()
    assert first.holds_lock is False
    second = Worker(interval=30)
    second.start()
    try:
        assert second.wait_until_ready(2)
        assert second.holds_lock is True
    finally:
        second.stop()


def test_worker_keeps_running_after_a_tick_error(db, monkeypatch):
    calls = {"n": 0}

    def flaky(session):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("falha isolada do tick")
        return {"processed": 0}

    monkeypatch.setattr("company_os.worker.tick", flaky)
    worker = Worker(interval=0.05)
    worker.start()
    try:
        deadline = time.time() + 3
        while time.time() < deadline and calls["n"] < 2:
            time.sleep(0.05)
        assert calls["n"] >= 2
    finally:
        worker.stop()
