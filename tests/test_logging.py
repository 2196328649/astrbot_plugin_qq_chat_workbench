import asyncio
import sys
import unittest
import uuid
from logging import LogRecord
from unittest.mock import Mock

import test_console as console_tests
from astrbot.api import logger
from astrbot_plugin_qq_chat_workbench.log_capture import LogCapture
from astrbot_plugin_qq_chat_workbench.store import trace_context


class LogCaptureTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = console_tests.ConsoleTests.asyncSetUp
    asyncTearDown = console_tests.ConsoleTests.asyncTearDown

    def install(self):
        plugin = self.plugin
        plugin.loop = asyncio.get_running_loop()
        plugin.log_capture = LogCapture(plugin.capture_log)
        self.addCleanup(plugin.log_capture.close)
        return plugin.log_capture

    async def test_new_nonpropagating_plugin_logger_keeps_first_log_and_trace(self):
        self.install()
        marker = uuid.uuid4().hex
        target = logger.getChild("plugin." + marker)
        target.propagate = False
        self.addCleanup(setattr, target, "propagate", True)
        token = trace_context.set(marker)
        try:
            line = sys._getframe().f_lineno + 1
            target.warning("first %s", marker)
        finally:
            trace_context.reset(token)
        await asyncio.sleep(0)
        rows = [row for row in self.plugin.queue if marker in row[3]]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], marker)
        self.assertEqual(rows[0][2], f"[{marker}] tests.test_logging:{line}")
        self.assertEqual(rows[0][3], f"first {marker}")

    async def test_propagation_captures_one_copy_without_changing_logger_settings(self):
        target = logger.getChild("capture." + uuid.uuid4().hex)
        before = (target.level, target.propagate, target.handlers[:], target.filters[:])
        capture = self.install()
        marker = uuid.uuid4().hex
        target.warning("once %s", marker)
        await asyncio.sleep(0)
        self.assertEqual(len([row for row in self.plugin.queue if marker in row[3]]), 1)
        capture.close()
        self.assertEqual(
            (target.level, target.propagate, target.handlers, target.filters), before
        )

    async def test_background_thread_keeps_context_and_exception(self):
        self.install()
        marker = uuid.uuid4().hex

        def emit():
            try:
                raise ValueError("capture exception " + marker)
            except ValueError:
                logger.exception("worker %s", marker)

        token = trace_context.set(marker)
        try:
            await asyncio.to_thread(emit)
        finally:
            trace_context.reset(token)
        await asyncio.sleep(0)
        rows = [row for row in self.plugin.queue if marker in row[3]]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], marker)
        self.assertIn("Traceback", rows[0][3])
        self.assertIn("ValueError: capture exception " + marker, rows[0][3])

    async def test_close_then_reload_restores_factory_and_does_not_duplicate(self):
        original_factory = logger.manager.getLogger
        capture = self.install()
        targets = set(capture.targets)
        capture.close()
        capture.close()
        self.assertEqual(logger.manager.getLogger, original_factory)
        self.assertTrue(all(capture not in target.handlers for target in targets))
        marker = uuid.uuid4().hex
        logger.warning("after close %s", marker)
        await asyncio.sleep(0)
        self.assertFalse(any(marker in row[3] for row in self.plugin.queue))
        self.install()
        logger.warning("after reload %s", marker)
        await asyncio.sleep(0)
        self.assertEqual(len([row for row in self.plugin.queue if marker in row[3]]), 1)

    def test_capture_failure_does_not_break_existing_log_output(self):
        callback = Mock(side_effect=RuntimeError("observer unavailable"))
        capture = LogCapture(callback)
        self.addCleanup(capture.close)
        logger.warning("Logging still returns normally")
        callback.assert_called_once()

    async def test_full_queue_is_bounded_and_stopped_plugin_ignores_records(self):
        capture = self.install()
        self.plugin.queue = [("", "INFO", "test", "old")] * 5000
        record = LogRecord("test", 30, "", 1, "overflow", (), None)
        capture.handle(record)
        await asyncio.sleep(0)
        self.assertEqual(len(self.plugin.queue), 5000)
        self.assertEqual(self.plugin.dropped, 1)
        self.plugin.active = False
        capture.handle(LogRecord("test", 30, "", 2, "stopped", (), None))
        await asyncio.sleep(0)
        self.assertEqual(self.plugin.dropped, 1)


if __name__ == "__main__":
    unittest.main()
