"""Run the unit-test suite and print a reproducible SmartCity test report."""

from __future__ import annotations

import subprocess
import sys
import time
import unittest
import os
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
TEST_DIRECTORY = REPOSITORY_ROOT / "tests"


def _git_commit() -> str:
    """Return the short commit currently checked out in the repository."""
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPOSITORY_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"
    return completed.stdout.strip() or "unavailable"


def main() -> int:
    """Discover and run all tests, then return a CI-friendly exit code."""
    start = time.perf_counter()
    os.chdir(REPOSITORY_ROOT)
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))
    commit = _git_commit()

    loader = unittest.TestLoader()
    suite = loader.discover(
        start_dir="tests",
        pattern="test_*.py",
    )

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    duration = time.perf_counter() - start
    passed = (
        result.testsRun
        - len(result.failures)
        - len(result.errors)
        - len(result.skipped)
    )
    successful = result.wasSuccessful()

    print("\n" + "=" * 65)
    print("       SMARTCITY INCIDENT PLATFORM - TEST REPORT")
    print("=" * 65)
    print(f"Git commit  : {commit}")
    print("Test command: python -m unittest discover -s tests -p 'test_*.py' -v")
    print(f"Total tests : {result.testsRun}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {len(result.failures)}")
    print(f"Errors      : {len(result.errors)}")
    print(f"Skipped     : {len(result.skipped)}")
    print(f"Duration    : {duration:.3f} seconds")
    print("-" * 65)

    if successful:
        print("FINAL RESULT: ALL TESTS PASSED")
        print("STATUS      : SUCCESS")
    else:
        print("FINAL RESULT: TESTS FAILED")
        print("STATUS      : FAILURE")

    print("=" * 65)
    return 0 if successful else 1


if __name__ == "__main__":
    sys.exit(main())
