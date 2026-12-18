"""Alert when IRCC's Express Entry processing times (or backlog) change."""
import json
import os
from datetime import datetime
from pathlib import Path

from common import TZ, fetch_json, in_window, notify

BASE = "https://www.canada.ca/content/dam/ircc/documents/json/"
FLPT = BASE + "flpt-en.json"                      # CEC, FSW, EE provincial nominees (monthly)
NON_COUNTRY = BASE + "data-ptime-non-country-en.json"  # Federal Skilled Trades
STATE = Path("processing_times.json")
LINK = ("https://www.canada.ca/en/immigration-refugees-citizenship/services/"
        "application/check-processing-times.html")

# key in flpt-en.json -> label
PROGRAMS = {
    "cec": "Canadian Experience Class",
    "fsw": "Federal Skilled Worker",
    "pnp-ee": "Provincial Nominees (Express Entry)",
}


def snapshot():
    flpt = fetch_json(FLPT)
    other = fetch_json(NON_COUNTRY)
    snap = {"updated": flpt["default-update"]["flpt_lastupdated"],
            "trades_updated": other["default-update"]["lastupdated"], "programs": {}}
    for key, label in PROGRAMS.items():
        snap["programs"][label] = {
            "time": flpt["current-flpt"].get(key, "n/a"),
            "waiting": flpt["total-people"].get(key, "n/a"),
        }
    snap["programs"]["Federal Skilled Trades"] = {
        "time": other["fed_skilled_trades"]["skilled_trades_ee"], "waiting": "n/a"}
    return snap


def describe(old, new):
    lines = []
    for label, cur in new["programs"].items():
        prev = (old or {}).get("programs", {}).get(label, {})
        for field, name in (("time", "processing"), ("waiting", "backlog")):
            if cur[field] == "n/a":
                continue
            was = f" (was {prev[field]})" if prev.get(field) not in (None, cur[field]) else ""
            lines.append(f"{label} {name}: {cur[field]}{was}")
    return lines


def main():
    topic = os.environ["NTFY_TOPIC"]
    now = datetime.now(TZ)
    if not in_window(now) and os.environ.get("FORCE") != "1":
        print(f"{now:%a %H:%M} Toronto: outside Mon-Fri 9-5, skipping")
        return

    new = snapshot()
    if not STATE.exists():
        STATE.write_text(json.dumps(new, indent=1))
        notify(topic, "EE processing-time monitor is running",
               f"Last IRCC update: {new['updated']}\n" + "\n".join(describe(None, new)),
               LINK, "hourglass_flowing_sand")
        print("initialised", new["updated"])
        return

    old = json.loads(STATE.read_text(encoding="utf-8-sig"))
    if old == new:
        print("no change (IRCC updated:", new["updated"] + ")")
        return
    changes = describe(old, new)
    note = "" if old["programs"] != new["programs"] else "No numbers changed.\n"
    body = f"IRCC updated: {new['updated']}\n{note}" + "\n".join(changes)
    notify(topic, "IRCC Express Entry processing times updated", body, LINK, "hourglass_flowing_sand")
    STATE.write_text(json.dumps(new, indent=1))
    print("notified:", changes)


if __name__ == "__main__":
    main()
