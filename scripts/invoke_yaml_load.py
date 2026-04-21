#!/usr/bin/env python3
"""
Drive script: calls /yaml-load/ repeatedly for 15 minutes.
Usage: python invoke_yaml_load.py <base_url>
Example: python invoke_yaml_load.py http://localhost:8000
"""

import sys
import time
import urllib.request
import urllib.parse
import urllib.error

DURATION_SECONDS = 15 * 60
INTERVAL_SECONDS = 5

PAYLOADS = [
    "key: value",
    "name: spmgoat\nversion: 1.2.4",
    "items:\n  - alpha\n  - beta\n  - gamma",
    "config:\n  debug: false\n  port: 8000",
]

def post(url, data):
    body = urllib.parse.urlencode({"data": data}).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception as e:
        return None, str(e)

def main():
    base_url = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
    endpoint = f"{base_url}/yaml-load/"

    print(f"Target : {endpoint}")
    print(f"Duration: {DURATION_SECONDS // 60} minutes, interval: {INTERVAL_SECONDS}s")
    print("-" * 50)

    start = time.time()
    count = 0
    payload_index = 0

    while time.time() - start < DURATION_SECONDS:
        payload = PAYLOADS[payload_index % len(PAYLOADS)]
        status, body = post(endpoint, payload)
        elapsed = int(time.time() - start)
        count += 1
        print(f"[{elapsed:4d}s] #{count:4d}  status={status}  payload={payload!r:.40s}")
        payload_index += 1
        time.sleep(INTERVAL_SECONDS)

    print("-" * 50)
    print(f"Done. {count} calls in {int(time.time() - start)}s.")

if __name__ == "__main__":
    main()
