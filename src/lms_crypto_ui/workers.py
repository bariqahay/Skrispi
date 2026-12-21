"""Qt workers keep CSV/large checksum work off the GUI thread."""
from __future__ import annotations

import csv
from threading import Event

from PySide6.QtCore import QThread, Signal


class DatasetWorker(QThread):
    complete = Signal(int, object)
    failed = Signal(int, str)
    cancelled = Signal(int)
    progress = Signal(int, int, int)

    def __init__(self, repository, operation: str, name: str, request_id: int, limit: int = 25):
        super().__init__()
        self.repository = repository
        self.operation = operation
        self.name = name
        self.request_id = request_id
        self.limit = limit
        self.stop = Event()

    def cancel(self):
        self.stop.set()

    def run(self):
        try:
            if self.operation == "preview":
                value = self.repository.preview(self.name, self.limit, self.stop)
            else:
                value = self.repository.integrity(self.name, self.stop,
                        lambda done, total: self.progress.emit(self.request_id, done, total))
            if self.stop.is_set():
                self.cancelled.emit(self.request_id)
            else:
                self.complete.emit(self.request_id, value)
        except InterruptedError:
            self.cancelled.emit(self.request_id)
        except (OSError, ValueError, UnicodeError, csv.Error) as exc:
            self.failed.emit(self.request_id, str(exc))
