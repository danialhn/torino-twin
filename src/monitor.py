"""Fetch the public 5T feed and prepare a compact dashboard snapshot."""
import datetime as dt
import json
import math
import pathlib
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = "https://opendata.5t.torino.it/get_fdt"
SENSORS = {"40095": (45.031137, 7.612029), "40097": (45.036389, 7.626645),
           "40098": (45.038504, 7.630939)}
UTC = dt.timezone.utc


def parse_time(value):
    result = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Missing timezone")
    return result.astimezone(UTC)


def tag(element):
    return element.tag.rsplit("}", 1)[-1]


def fetch():
    request = urllib.request.Request(URL, headers={"Accept": "application/xml",
                                                   "User-Agent": "TorinoTwin/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read(16_000_001)
    if len(raw) > 16_000_000:
        raise ValueError("Feed too large")
    root = ET.fromstring(raw)
    if tag(root) != "traffic_data" or root.get("source") != "5T":
        raise ValueError("Unexpected feed")
    start, end = (parse_time(root.attrib[k]) for k in ("start_time", "end_time"))
    if (end - start).total_seconds() != 300:
        raise ValueError("Unexpected measurement interval")
    matches = {key: [] for key in SENSORS}
    for element in root:
        sid = element.get("lcd1")
        if tag(element) != "FDT_data" or sid not in matches:
            continue
        try:
            child = next(x for x in element if tag(x) == "speedflow")
            flow, speed = (float(child.attrib[k]) for k in ("flow", "speed"))
            lat, lon, accuracy = (float(element.attrib[k]) for k in ("lat", "lng", "accuracy"))
            ref = SENSORS[sid]
            valid = (all(math.isfinite(x) for x in (flow, speed, lat, lon, accuracy))
                     and flow >= 0 and speed >= 0 and accuracy >= 90
                     and abs(lat-ref[0]) <= .0006 and abs(lon-ref[1]) <= .0006
                     and element.get("period") == "5" and element.get("direction") == "positive"
                     and "orbassano" in element.get("Road_name", "").lower())
            matches[sid].append({"flow_veh_h": flow, "speed_kmh": speed,
                                 "accuracy": accuracy, "valid": valid})
        except (ValueError, KeyError, StopIteration):
            matches[sid].append({"valid": False})
    return {"start": start.isoformat(), "end": end.isoformat(),
            "sensors": {key: rows[0] if len(rows) == 1 else {"valid": False}
                        for key, rows in matches.items()}}


if __name__ == "__main__":
    import os
    import urllib.error
    path = ROOT / "dashboard/data/history.json"
    history = []
    previous_url = os.environ.get("PREVIOUS_URL")
    if previous_url:
        try:
            with urllib.request.urlopen(previous_url, timeout=15) as response:
                history = json.load(response).get("history", [])
        except (OSError, ValueError):
            pass
    elif path.exists():
        history = json.loads(path.read_text()).get("history", [])
    sample = fetch()
    history = [row for row in history if row.get("start") != sample["start"]]
    history = sorted(history + [sample], key=lambda row: row["start"])[-288:]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fetched_utc": dt.datetime.now(UTC).isoformat(),
                                "source": URL, "history": history}, indent=2))
