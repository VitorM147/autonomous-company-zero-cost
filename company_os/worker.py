"""Optional in-process queue loop.

COMPANY_OS_WORKER=1 starts one thread with the app. The thread holds a
Postgres advisory lock for its lifetime so a second process does not tick.
Task claims still use FOR UPDATE SKIP LOCKED, so a manual POST /tick can run
beside the loop without taking the same row. Shutdown sets an event, joins
the thread, and drops the lock.
"""

from __future__ import annotations

import logging
import threading

from sqlalchemy import text

from company_os.config import settings
from company_os.db import engine, session_scope
from company_os.engine import tick
from company_os.injection import redact

log = logging.getLogger("company_os.worker")

# Stable key. Session-level advisory locks die with the connection.
WORKER_LOCK_KEY = 8741001


class Worker:
    def __init__(self, interval: float | None = None) -> None:
        chosen = float(settings.poll_seconds if interval is None else interval)
        self.interval = chosen if chosen > 0 else 1.0
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._guard = threading.Lock()
        self._thread: threading.Thread | None = None
        self._lock_conn = None
        self.holds_lock = False
        self._announced_wait = False

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._ready.clear()
        self._thread = threading.Thread(target=self._loop, name="company-os-worker", daemon=False)
        self._thread.start()

    def wait_until_ready(self, timeout: float = 2.0) -> bool:
        return self._ready.wait(timeout)

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout)
        self._release()

    def _try_lock(self) -> bool:
        with self._guard:
            if self._lock_conn is None:
                self._lock_conn = engine.connect()
            got = self._lock_conn.execute(
                text("SELECT pg_try_advisory_lock(:key)"),
                {"key": WORKER_LOCK_KEY},
            ).scalar()
            self._lock_conn.commit()
            self.holds_lock = bool(got)
            return self.holds_lock

    def _release(self) -> None:
        with self._guard:
            conn = self._lock_conn
            self._lock_conn = None
            self.holds_lock = False
        if conn is None:
            return
        try:
            conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": WORKER_LOCK_KEY})
            conn.commit()
        except Exception:
            log.warning("não foi possível soltar o lock do worker")
        finally:
            # Drop the physical connection so a pooled session cannot keep the lock.
            conn.invalidate()
            conn.close()

    def _loop(self) -> None:
        try:
            while not self._stop.is_set():
                if not self.holds_lock:
                    try:
                        acquired = self._try_lock()
                    except Exception as exc:
                        log.warning("lock do worker falhou: %s", redact(str(exc))[:300])
                        acquired = False
                    self._ready.set()
                    if not acquired:
                        if not self._announced_wait:
                            log.warning(
                                "outro worker já segura o lock %s; este processo não processa a fila",
                                WORKER_LOCK_KEY,
                            )
                            self._announced_wait = True
                        self._stop.wait(self.interval)
                        continue
                try:
                    with session_scope() as session:
                        tick(session)
                except Exception as exc:
                    log.warning("tick falhou: %s", redact(str(exc))[:300])
                self._stop.wait(self.interval)
        finally:
            self._ready.set()
            self._release()
