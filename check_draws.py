"""Check the IRCC Express Entry rounds feed and send an ntfy alert for new draws."""
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

URL = "https://www.canada.ca/content/dam/ircc/documents/json/ee_rounds_123_en.json"
STATE = Path("last_draw.txt")
TZ = ZoneInfo("America/Toronto")
LINK = ("https://www.canada.ca/en/immigration-refugees-citizenship/services/"
        "immigrate-canada/express-entry/submit-profile/rounds-invitations.html")


def num(r):
    """Draw number as int; tolerates old entries like '91b'."""
    m = re.match(r"\d+", str(r["drawNumber"]))
    return int(m.group()) if m else 0


def in_window(now):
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


def notify(topic, title, body):
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}", data=body.encode("utf-8"), method="POST",
        headers={"Title": title, "Tags": "maple_leaf,bell", "Priority": "high", "Click": LINK},
    )
    http(req, tries=3, timeout=20)


def main():
    topic = os.environ["NTFY_TOPIC"]
    now = datetime.now(TZ)
    if not in_window(now) and os.environ.get("FORCE") != "1":
        print(f"{now:%a %H:%M} Toronto: outside Mon-Fri 9-5, skipping")
        return

    req = urllib.request.Request(URL, headers={"User-Agent": "curl/8.5.0", "Accept": "*/*"})
    rounds = json.loads(http(req))["rounds"]
    newest = max(num(r) for r in rounds)

    if not STATE.exists():
        STATE.write_text(str(newest))
        notify(topic, "EE monitor is running",
               f"Watching Express Entry draws. Latest right now is #{newest}.")
        print("initialised at", newest)
        return

    last = int(STATE.read_text().strip())
    new = sorted((r for r in rounds if num(r) > last),
                 key=num)
    for r in new:
        notify(topic,
               f"Express Entry draw #{r['drawNumber']}: CRS {r['drawCRS']}",
               f"{r['drawName']}\n{r['drawText2']}\n"
               f"{r['drawSize']} invitations, lowest CRS {r['drawCRS']}\n{r['drawDateFull']}")
        print("notified", r["drawNumber"])
    if new:
        STATE.write_text(str(newest))
    else:
        print(f"no new draw (latest #{newest})")


if __name__ == "__main__":
    main()
