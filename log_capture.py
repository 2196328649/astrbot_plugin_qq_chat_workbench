from contextlib import suppress
from logging import Handler
from threading import RLock
from weakref import WeakSet

from astrbot.api import logger


class LogCapture(Handler):
    """Observe framework loggers without replacing their output or log levels."""

    def __init__(self, capture):
        super().__init__(level="DEBUG")
        self.capture = capture
        self.seen = WeakSet()
        self.targets = set()
        self.registration_lock = RLock()
        self.active = True
        self.manager = logger.manager
        self.original_get_logger = self.manager.getLogger

        def get_logger(name):
            target = self.original_get_logger(name)
            self.attach(target)
            return target

        self.get_logger = get_logger
        self.manager.getLogger = get_logger
        logger.addHandler(self)
        self.attach(logger.root)
        for target in self.manager.loggerDict.copy().values():
            if hasattr(target, "addHandler"):
                self.attach(target)

    def attach(self, target):
        with self.registration_lock:
            if self.active:
                target.addHandler(self)
                self.targets.add(target)

    def emit(self, record):
        if not self.active:
            return
        with suppress(Exception):
            if record in self.seen:
                return
            self.seen.add(record)
            self.capture(record)

    def close(self):
        with self.registration_lock:
            self.active = False
            if self.manager.getLogger is self.get_logger:
                self.manager.getLogger = self.original_get_logger
            for target in self.targets:
                target.removeHandler(self)
            self.targets.clear()
        super().close()
