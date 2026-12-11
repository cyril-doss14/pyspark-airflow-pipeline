"""Download one month of NYC yellow-taxi trips and the zone lookup from the
NYC Taxi & Limousine Commission's public bucket."""
import argparse
from pathlib import Path

import requests

BASE = "https://d37ci6vzurychx.cloudfront.net"
RAW = Path("data/raw")


def get(url: str, dest: Path) -> Path:
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    return dest


def main(month: str) -> Path:
    get(f"{BASE}/misc/taxi_zone_lookup.csv", RAW / "taxi_zone_lookup.csv")
    return get(f"{BASE}/trip-data/yellow_tripdata_{month}.parquet", RAW / f"yellow_tripdata_{month}.parquet")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--month", default="2024-01", help="YYYY-MM")
    print(main(p.parse_args().month))
