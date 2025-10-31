import time
import sys
import urllib.request

URL = "http://127.0.0.1:5050/?username=alice&password=password123"

def main():
    for _ in range(60):
        try:
            with urllib.request.urlopen(URL, timeout=1) as resp:  # nosec B310 (test-only)
                if resp.status in (200, 401):
                    return 0
        except Exception:
            time.sleep(1)
    print("App did not become ready within timeout", file=sys.stderr)
    return 1

if __name__ == "__main__":
    sys.exit(main())
