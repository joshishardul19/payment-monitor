"""openapi.json: the API's contract, written down as a file.

FastAPI builds this description from schemas.py and api.py. The frontend's
TypeScript types are generated from the saved file, so it must stay up to date
(tests/test_contract.py checks that).
"""

import json

from payment_monitor.main import create_app
from payment_monitor.settings import REPO_ROOT

OPENAPI_PATH = REPO_ROOT / "openapi.json"


def openapi_text() -> str:
    """What openapi.json should contain, for the API as it is right now."""
    description = create_app().openapi()
    return json.dumps(description, indent=2, ensure_ascii=False) + "\n"
