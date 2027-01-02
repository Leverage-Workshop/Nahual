"""Build route-map.html from the route CSVs. Run: python3 build_route_map.py"""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_rows(name: str) -> list[dict[str, str]]:
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit(f"{name} has no rows")
    return rows


def main() -> None:
    template = (HERE / "route-map.template.html").read_text(encoding="utf-8")
    basemap = json.loads((HERE / "basemap.json").read_text(encoding="utf-8"))
    data = {
        "routes": read_rows("routes.csv"),
        "waypoints": read_rows("waypoints.csv"),
        "payoffs": read_rows("payoffs.csv"),
        "places": read_rows("places.csv"),
        "basemap": basemap,
    }
    known = {p["place"] for p in data["places"]}
    missing = {w["place"] for w in data["waypoints"]} - known
    if missing:
        raise SystemExit(f"places.csv is missing: {sorted(missing)}")
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (HERE / "route-map.html").write_text(template.replace("__DATA__", blob), encoding="utf-8")
    print(f"route-map.html built from {len(data['routes'])} routes")


if __name__ == "__main__":
    main()
