"""Helpers shared by the monitors."""
import json
import sys
import time
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Toronto")
# canada.ca stalls requests that claim to be a browser; a curl-style UA works.
HEADERS = {"User-Agent": "curl/8.5.0", "Accept": "*/*"}


def in_window(now=None):
    """Mon-Fri, 9am-5pm Toronto time."""
    now = now or datetime.now(TZ)
    return now.weekday() < 5 and 9 <= now.hour < 17


def http(req, tries=3, timeout=25):
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            print(f"attempt {i + 1} failed: {e}", file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise SystemExit("giving up fetching")


def fetch_json(url):
    return json.loads(http(urllib.request.Request(url, headers=HEADERS)))


def notify(topic, title, body, link=None, tags="maple_leaf,bell"):
    headers = {"Title": title, "Tags": tags, "Priority": "high"}
    if link:
        headers["Click"] = link
    req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode("utf-8"),
                                 method="POST", headers=headers)
    http(req, tries=3, timeout=20)
