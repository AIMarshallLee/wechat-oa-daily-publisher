import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from runtime import RunContext, RunLock  # noqa: E402


class RuntimeSafetyTest(unittest.TestCase):
    def test_active_lock_rejects_second_run(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime_dir = Path(directory)
            with RunLock(runtime_dir, "daily_gen"):
                with self.assertRaisesRegex(RuntimeError, "任务锁"):
                    with RunLock(runtime_dir, "daily_gen"):
                        pass

    def test_failure_creates_a_report(self):
        with tempfile.TemporaryDirectory() as directory:
            run = RunContext(Path(directory), "test")
            try:
                raise ValueError("预期失败")
            except ValueError as error:
                report = run.failure(error)
            self.assertTrue(report.exists())
            self.assertIn("预期失败", report.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
