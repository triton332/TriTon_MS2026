"""Run unittest with an explicit failure for an empty or skipped-only suite."""
from pathlib import Path
import sys
import unittest


def run(directory: Path) -> int:
    suite = unittest.defaultTestLoader.discover(str(directory))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.testsRun == len(result.skipped):
        print("No tests executed", file=sys.stderr)
        return 1
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(run(Path(__file__).resolve().parents[1] / "tests"))
