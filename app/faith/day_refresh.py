"""Warm one hosted practice agency after its owner moves the clock.

There is at most one worker and one requested day. The database clock is the
source of truth. A restart or a missed refresh is safe because every reader
still passes through engine.ensure before it reads the results.
"""
import logging
import threading
from . import engine


class DayRefresh:
    def __init__(self, settings):
        self.settings = settings
        self.lock = threading.Lock()
        self.worker = None
        self.requested = 0
        self.failed = False

    def request(self):
        with self.lock:
            self.requested += 1
            self.failed = False
            if self.worker is None:
                self.worker = threading.Thread(target=self._run, name="faith-day", daemon=True)
                self.worker.start()

    def state(self):
        with self.lock:
            if self.worker is not None:
                return "working"
            return "failed" if self.failed else "idle"

    def _run(self):
        while True:
            with self.lock:
                current = self.requested
            failed = False
            try:
                engine.ensure(self.settings, whole=True, cancelled=lambda: current != self.requested)
            except Exception as error:
                # Keep database details and patient information out of operational logs.
                logging.error("Practice day refresh failed (%s)", type(error).__name__)
                failed = True
            with self.lock:
                if current == self.requested:
                    self.worker = None
                    self.failed = failed
                    return
