"""Exercise the installed filelock wheel using a private, disposable directory."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filelock import FileLock, Timeout


def attempt_lock(path):
    try:
        with FileLock(path, timeout=0.25):
            return "acquired"
    except Timeout:
        return "timeout"


class FileLockTest(unittest.TestCase):
    def child_result(self, path):
        return subprocess.check_output(
            [sys.executable, "-I", __file__, "--attempt", str(path)],
            text=True,
            timeout=15,
        ).strip()

    def test_exclusion_and_release(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.lock"
            lock = FileLock(path)
            with lock:
                with lock:
                    self.assertEqual(lock.lock_counter, 2)
                self.assertEqual(self.child_result(path), "timeout")
            self.assertEqual(self.child_result(path), "acquired")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--attempt"]:
        print(attempt_lock(sys.argv[2]))
    else:
        unittest.main()
