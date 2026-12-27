from payment_monitor.contract import OPENAPI_PATH, openapi_text


def test_openapi_json_matches_the_api() -> None:
    """Fails if you change the API but forget to regenerate the contract."""
    saved = OPENAPI_PATH.read_text(encoding="utf-8")

    assert saved == openapi_text(), (
        "openapi.json is out of date. From the repo root, run: "
        "./scripts/generate-api.sh"
    )
