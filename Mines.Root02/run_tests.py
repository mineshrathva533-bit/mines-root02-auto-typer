"""
Test runner for mines.root02 test suite.
Discovers and executes all unit tests using Python's built-in unittest framework.
"""

import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))


def run_all_tests():
    print("=" * 60)
    print(" mines.root02 - Automated Test Suite Execution")
    print("=" * 60)

    loader = unittest.TestLoader()
    suite = loader.discover(start_dir="tests", pattern="test_*.py")

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 60)
    print(f" Tests Run:      {result.testsRun}")
    print(f" Failures:       {len(result.failures)}")
    print(f" Errors:         {len(result.errors)}")
    print(f" Success Status: {'PASSED' if result.wasSuccessful() else 'FAILED'}")
    print("=" * 60)

    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(run_all_tests())
