"""Check the IRCC Express Entry rounds feed and send an ntfy alert for new draws."""
import os
import re
from datetime import datetime
from pathlib import Path

from common import TZ, fetch_json, in_window, notify as _notify

URL = "https://www.canada.ca/content/dam/ircc/documents/json/ee_rounds_123_en.json"
STATE = Path("last_draw.txt")
LINK = ("https://www.canada.ca/en/immigration-refugees-citizenship/services/"
        "immigrate-canada/express-entry/submit-profile/rounds-invitations.html")


def notify(topic, title, body):
    _notify(topic, title, body, link=LINK)


def num(r):
    """Draw number as int; tolerates old entries like '91b'."""
    m = re.match(r"\d+", str(r["drawNumber"]))
    return int(m.group()) if m else 0


def main():
    topic = os.environ["NTFY_TOPIC"]
    now = datetime.now(TZ)
    if not in_window(now) and os.environ.get("FORCE") != "1":
        print(f"{now:%a %H:%M} Toronto: outside Mon-Fri 9-5, skipping")
        return

    rounds = fetch_json(URL)["rounds"]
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
