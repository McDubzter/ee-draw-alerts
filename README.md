# EE alerts

Two monitors run on GitHub Actions and push to ntfy.sh (topic in the `NTFY_TOPIC` repo secret).
Both only run Mon-Fri, 9am-5pm Toronto time.

| Monitor | Source | Schedule | State file |
|---|---|---|---|
| New Express Entry draw | `ee_rounds_123_en.json` | every 5 min | `last_draw.txt` |
| Express Entry processing times / backlog (CEC, FSW, PNP-EE, FST) | `flpt-en.json`, `data-ptime-non-country-en.json` | hourly (IRCC updates ~monthly) | `processing_times.json` |

`common.py` has the shared fetch / notify helpers. canada.ca stalls browser-like User-Agents, so requests use a curl-style one.
