import os
import sys

# Test setup: harmless settings so that the code can be imported without a real .env file (no test connects to anything)
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://user:pass@localhost:5432/testdb"
)
os.environ.setdefault("GEMINI_API_KEY", "dummy-key")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-tests")

# Test setup: the evaluation scripts are not a package, so their folder is added to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "evaluation"))
