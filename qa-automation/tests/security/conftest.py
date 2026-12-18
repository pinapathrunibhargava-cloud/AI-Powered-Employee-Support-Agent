from pathlib import Path
import sys

TESTS_ROOT = Path(__file__).resolve().parents[1]
if str(TESTS_ROOT) not in sys.path:
    sys.path.insert(0, str(TESTS_ROOT))

from stage4_support import qa_client, qa_db, qa_isolated_env  # noqa: E402, F401
