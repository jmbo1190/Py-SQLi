import json
import time
import urllib.parse
import urllib.request

APP_URL = "http://127.0.0.1:5050"


def _get(path: str, params: dict[str, str] | None = None, timeout: float = 5.0):
    url = APP_URL + path
    if params:
        qs = urllib.parse.urlencode(params)
        url = f"{url}?{qs}"
    with urllib.request.urlopen(url, timeout=timeout) as resp:  # nosec B310 (test-only)
        body = resp.read().decode("utf-8")
        return resp.getcode(), json.loads(body)


def wait_for_app(timeout_seconds: int = 60):
    start = time.time()
    while time.time() - start < timeout_seconds:
        try:
            # Hit a URL that returns JSON to avoid parse errors on HTML index
            with urllib.request.urlopen(APP_URL + "/?username=alice&password=password123", timeout=1) as resp:  # nosec B310
                if resp.status in (200, 401):
                    return True
        except Exception:
            time.sleep(1)
    raise TimeoutError("App did not become ready on http://127.0.0.1:5050 within timeout")


def test_app_login_and_injection():
    # Wait for app
    wait_for_app(60)

    # 1) Valid credentials should succeed
    code, data = _get("/", {"username": "alice", "password": "password123"})
    assert code == 200, data
    assert data.get("ok") is True

    # 2) Injection should bypass auth on vulnerable route
    # Use MySQL-friendly comment that doesn't require a trailing space
    inj_user = "' OR 1=1 #"
    code, data = _get("/", {"username": inj_user, "password": "anything"})
    assert code == 200, data
    assert data.get("ok") is True
