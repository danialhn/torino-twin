"""Fit local SUMO demand to a supplied count profile or a synthetic example."""
import argparse
import csv
import base64
import gzip
import io
import json
import shutil
import xml.etree.ElementTree as ET
import numpy as np
import sumo_runner as sim


def prepare_network():
    if not sim.NET.exists():
        sim.NET.parent.mkdir(parents=True, exist_ok=True)
        encoded = "".join(f.read_text().strip() for f in sorted((sim.P / "network").glob("orbassano.part*.b64")))
        with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(encoded))) as source:
            with sim.NET.open("wb") as target:
                shutil.copyfileobj(source, target)


def read_profile(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 12:
        raise ValueError("Expected 12 consecutive five-minute bins")
    values = np.array([[float(r[s]) for s in sim.S] for r in rows])
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Counts must be finite and nonnegative")
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default=str(sim.P / "examples/synthetic_counts.csv"))
    parser.add_argument("--iterations", type=int, default=5)
    args = parser.parse_args()
    from pathlib import Path
    target = read_profile(Path(args.profile))
    if args.iterations < 1:
        raise ValueError("Iterations must be positive")
    prepare_network()
    x = target.copy()
    best = None
    for i in range(args.iterations):
        y, health, _ = sim.run(x, f"fit_{i}", 2026)
        mae = float(np.abs(y-target).mean())
        score = mae + .01 * health["waiting"]
        if best is None or score < best[0]:
            best = (score, x.copy(), y.copy(), health, i)
        x = np.clip(x * np.clip((target+1)/(y+1), .6, 1.7)**.65, 1, 700)
    score, rates, prediction, health, iteration = best
    out = sim.P / "runs" / "calibration"
    out.mkdir(parents=True, exist_ok=True)
    (out / "fit.json").write_text(json.dumps({
        "sensor_order": sim.S, "rates_per_5min": rates.tolist(),
        "simulated_counts": prediction.tolist(), "count_mae": float(np.abs(prediction-target).mean()),
        "score": score, "selected_iteration": iteration, "health": health,
        "scope": "Independent local screenlines; provisional lane coverage"
    }, indent=2))
    print("Saved", out / "fit.json")


if __name__ == "__main__":
    main()
