import os
from pathlib import Path

import pytest

# `extralit` reads EXTRALIT_API_KEY once, when it is imported, and the unit tests expect CI's key, so set it
# here, before any test module imports `extralit`. Integration tests use a real server and delete its `test-*`
# data afterwards, so they only run when you set the key yourself, as CI does.
_API_KEY_FROM_USER = bool(os.environ.get("EXTRALIT_API_KEY"))
if not _API_KEY_FROM_USER:
    os.environ["EXTRALIT_API_KEY"] = "extralit.apikey"

_INTEGRATION_DIR = Path(__file__).parent / "integration"


def pytest_addoption(parser):
    parser.addoption(
        "--runslow",
        action="store_true",
        default=False,
        help="run tests marked as slow (e.g. live Hugging Face Hub network tests)",
    )


def pytest_collection_modifyitems(config, items):
    run_slow = config.getoption("--runslow")
    skip_slow = pytest.mark.skip(reason="slow test omitted by default; pass --runslow to run")
    skip_integration = pytest.mark.skip(reason="needs a server: set EXTRALIT_API_URL and EXTRALIT_API_KEY to run")
    for item in items:
        if "slow" in item.keywords and not run_slow:
            item.add_marker(skip_slow)
        if not _API_KEY_FROM_USER and _INTEGRATION_DIR in item.path.parents:
            item.add_marker(skip_integration)
