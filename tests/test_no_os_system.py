import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r"\bos\s*\.\s*system\s*\(")


class TestNoOsSystem(unittest.TestCase):
    def test_no_os_system_in_python_sources(self):
        offenders = []
        for path in ROOT.rglob("*.py"):
            if ".git" in path.parts:
                continue
            if PATTERN.search(path.read_text(encoding="utf-8", errors="ignore")):
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual([], offenders, "os.system is forbidden: " + ", ".join(offenders))


if __name__ == "__main__":
    unittest.main()
