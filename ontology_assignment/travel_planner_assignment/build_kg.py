#!/usr/bin/env python3
"""
Convert TravelPlanner reference data (JSONL) into an RDF knowledge graph.

Usage examples
--------------
  # one city, for fast debugging
  python build_kg.py --data ../TravelPlanner/database --city Dallas --out dallas.ttl

  # everything in train + validation
  python build_kg.py --data ../TravelPlanner/database --out kg_all.ttl

  # include the big test file as well, and use a 3 km near-threshold
  python build_kg.py --data ../TravelPlanner/database --splits train validation test --near-km 3

Data source: Xie et al. (2024), TravelPlanner, https://github.com/OSU-NLP-Group/TravelPlanner
"""
import argparse
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF, RDFS, XSD

SDO = Namespace("https://schema.org/")
TP = Namespace("http://example.org/travelplanner#")
D = Namespace("http://example.org/travelplanner/data/")

RE_ATTR = re.compile(r"^Attractions in (.+)$")
RE_REST = re.compile(r"^Restaurants in (.+)$")
RE_ACC = re.compile(r"^Accommodations in (.+)$")
RE_FLIGHT = re.compile(r"^Flight from (.+) to (.+) on (\d{4}-\d{2}-\d{2})$")
RE_DRIVE = re.compile(r"^Self-driving from (.+) to (.+)$")
RE_TAXI = re.compile(r"^Taxi from (.+) to (.+)$")
RE_ROUTE_TEXT = re.compile(
    r"^(self-driving|taxi),\s*from (.+?) to (.+?),\s*duration:\s*(.+?),"
    r"\s*distance:\s*([\d,\.]+)\s*km(?:,\s*cost:\s*([\d,\.]+))?",
    re.I,
)


# ----------------------------------------------------------------- helpers --
def slug(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower() or "x"


def short_hash(*parts):
    return hashlib.md5("|".join(map(str, parts)).encode("utf-8")).hexdigest()[:6]


def clean(value):
    """Return None for NaN / empty / placeholder values, else the value."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, str) and value.strip() in ("", "-", "nan", "NaN"):
        return None
    return value


def to_num(value):
    """'1,433' -> 1433.0 ; None if not numeric."""
    value = clean(value)
    if value is None:
        return None
    try:
        return float(str(value).replace(",", ""))
    except ValueError:
        return None


def parse_minutes(text):
    """'14 hours 4 mins' / '1 hours 40 minutes' / '2 days 1 hour' -> minutes."""
    days = re.search(r"(\d+)\s*day", text)
    hours = re.search(r"(\d+)\s*hour", text)
    mins = re.search(r"(\d+)\s*min", text)
    if not (days or hours or mins):
        return None
    return (int(days.group(1)) * 1440 if days else 0) + \
           (int(hours.group(1)) * 60 if hours else 0) + \
           (int(mins.group(1)) if mins else 0)


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dlmb = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def parse_route(text):
    """Parse the self-driving / taxi sentence. Returns dict or None."""
    m = RE_ROUTE_TEXT.match(text.strip())
    if not m:
        return None  # e.g. 'No valid information.'
    return {
        "mode": m.group(1).lower(),
        "duration": parse_minutes(m.group(4)),
        "km": to_num(m.group(5)),
        "cost": to_num(m.group(6)),
    }


# ------------------------------------------------------------------ loading --
def load_records(data_dir, splits, cities):
    """Read the JSONL files and de-duplicate across trips."""
    attractions, restaurants, accommodations = {}, {}, {}
    flights, routes = {}, {}
    stats = Counter()

    def wanted(*names):
        return not cities or any(n in cities for n in names)

    for split in splits:
        path = Path(data_dir) / f"{split}_ref_info.jsonl"
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                rec = json.loads(line)
                stats["trips_read"] += 1
                for key, val in rec.items():
                    m = RE_ATTR.match(key)
                    if m and isinstance(val, list) and wanted(m.group(1)):
                        for it in val:
                            name = clean(it.get("Name"))
                            if name:
                                attractions.setdefault((m.group(1), name), it)
                        continue
                    m = RE_REST.match(key)
                    if m and isinstance(val, list) and wanted(m.group(1)):
                        for it in val:
                            name = clean(it.get("Name"))
                            if name:
                                k = (m.group(1), name, it.get("Average Cost"),
                                     it.get("Aggregate Rating"), it.get("Cuisines"))
                                restaurants.setdefault(k, it)
                        continue
                    m = RE_ACC.match(key)
                    if m and isinstance(val, list) and wanted(m.group(1)):
                        for it in val:
                            name = clean(it.get("NAME"))
                            if name:
                                k = (m.group(1), name, it.get("price"), it.get("room type"),
                                     it.get("minimum nights"), it.get("maximum occupancy"))
                                accommodations.setdefault(k, it)
                        continue
                    m = RE_FLIGHT.match(key)
                    if m:
                        if not isinstance(val, list):
                            stats["flight_none"] += 1  # 'There is no flight ...'
                            continue
                        for it in val:
                            o, d = it.get("OriginCityName"), it.get("DestCityName")
                            if wanted(o, d):
                                flights.setdefault(
                                    (it.get("Flight Number"), it.get("FlightDate"), o, d), it)
                        continue
                    for regex, mode in ((RE_DRIVE, "self-driving"), (RE_TAXI, "taxi")):
                        m = regex.match(key)
                        if m:
                            o, d = m.group(1), m.group(2)
                            if not wanted(o, d):
                                break
                            parsed = parse_route(val) if isinstance(val, str) else None
                            if parsed is None:
                                stats["route_no_info"] += 1
                            else:
                                routes.setdefault((mode, o, d), parsed)
                            break
    return attractions, restaurants, accommodations, flights, routes, stats


# ------------------------------------------------------------------ building --
def build_graph(attractions, restaurants, accommodations, flights, routes, near_km):
    g = Graph()
    for prefix, ns in (("schema", SDO), ("tp", TP), ("d", D), ("xsd", XSD), ("rdfs", RDFS)):
        g.bind(prefix, ns)

    city_nodes = {}

    def city(name):
        if name not in city_nodes:
            node = D["city/" + slug(name)]
            g.add((node, RDF.type, TP.City))
            g.add((node, SDO.name, Literal(name)))
            city_nodes[name] = node
        return city_nodes[name]

    def add_text(node, prop, value):
        value = clean(value)
        if value is not None:
            g.add((node, prop, Literal(str(value).strip())))

    def add_num(node, prop, value, datatype=XSD.decimal):
        num = to_num(value)
        if num is not None:
            g.add((node, prop, Literal(num, datatype=datatype)))

    # --- attractions -----------------------------------------------------
    by_city = {}
    for (c, name), it in attractions.items():
        node = D[f"attraction/{slug(c)}/{slug(name)}"]
        g.add((node, RDF.type, SDO.TouristAttraction))
        g.add((node, SDO.name, Literal(name)))
        g.add((node, TP.locatedIn, city(c)))
        add_text(node, SDO.address, it.get("Address"))
        add_text(node, SDO.telephone, it.get("Phone"))
        add_text(node, SDO.url, it.get("Website"))
        lat, lon = to_num(it.get("Latitude")), to_num(it.get("Longitude"))
        if lat is not None and lon is not None:
            g.add((node, SDO.latitude, Literal(lat, datatype=XSD.double)))
            g.add((node, SDO.longitude, Literal(lon, datatype=XSD.double)))
            by_city.setdefault(c, []).append((node, lat, lon))

    # --- near links (replaces the paper's review-overlap links) ----------
    n_links = 0
    for c, items in by_city.items():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                km = haversine_km(a[1], a[2], b[1], b[2])
                if km <= near_km:
                    g.add((a[0], TP.near, b[0]))
                    g.add((b[0], TP.near, a[0]))
                    for src, dst in ((a[0], b[0]), (b[0], a[0])):
                        link = D[f"link/{src.split('/')[-2]}/{src.split('/')[-1]}__{dst.split('/')[-1]}"]
                        g.add((link, RDF.type, TP.NearLink))
                        g.add((link, TP.source, src))
                        g.add((link, TP.target, dst))
                        g.add((link, TP.distanceKm,
                               Literal(round(km, 3), datatype=XSD.decimal)))
                        n_links += 1

    # --- restaurants + cuisines -------------------------------------------
    for (c, name, *_), it in restaurants.items():
        node = D[f"restaurant/{slug(c)}/{slug(name)}-{short_hash(*_, name)}"]
        g.add((node, RDF.type, SDO.Restaurant))
        g.add((node, SDO.name, Literal(name)))
        g.add((node, TP.locatedIn, city(c)))
        add_num(node, TP.averageCost, it.get("Average Cost"))
        add_num(node, TP.ratingValue, it.get("Aggregate Rating"))
        for cuisine in str(clean(it.get("Cuisines")) or "").split(","):
            cuisine = cuisine.strip()
            if cuisine:
                cn = D["cuisine/" + slug(cuisine)]
                g.add((cn, RDF.type, TP.Cuisine))
                g.add((cn, RDFS.label, Literal(cuisine)))
                g.add((node, TP.serves, cn))

    # --- accommodations --------------------------------------------------
    for (c, name, *_), it in accommodations.items():
        node = D[f"accommodation/{slug(c)}/{slug(name)}-{short_hash(*_, name)}"]
        g.add((node, RDF.type, SDO.Accommodation))
        g.add((node, SDO.name, Literal(name)))
        g.add((node, TP.locatedIn, city(c)))
        add_num(node, TP.pricePerNight, it.get("price"))
        add_text(node, TP.roomType, it.get("room type"))
        add_num(node, TP.minimumNights, it.get("minimum nights"), XSD.integer)
        add_num(node, TP.maxOccupancy, it.get("maximum occupancy"), XSD.integer)
        add_num(node, TP.ratingValue, it.get("review rate number"))
        for rule in str(clean(it.get("house_rules")) or "").split("&"):
            rule = rule.strip()
            if rule:
                g.add((node, TP.houseRule, Literal(rule)))

    # --- flights ---------------------------------------------------------
    for (num, date, o, d), it in flights.items():
        node = D[f"flight/{slug(num)}-{date}"]
        g.add((node, RDF.type, SDO.Flight))
        g.add((node, TP.flightNumber, Literal(str(num))))
        add_num(node, TP.price, it.get("Price"))
        g.add((node, TP.flightDate, Literal(date, datatype=XSD.date)))
        add_text(node, TP.departureTime, it.get("DepTime"))
        add_text(node, TP.arrivalTime, it.get("ArrTime"))
        mins = parse_minutes(str(it.get("ActualElapsedTime") or ""))
        if mins is not None:
            g.add((node, TP.durationMinutes, Literal(mins, datatype=XSD.integer)))
        add_num(node, TP.distanceMiles, it.get("Distance"))
        g.add((node, TP.origin, city(o)))
        g.add((node, TP.destination, city(d)))

    # --- ground routes ---------------------------------------------------
    for (mode, o, d), r in routes.items():
        node = D[f"route/{mode}/{slug(o)}__{slug(d)}"]
        g.add((node, RDF.type, TP.SelfDrivingRoute if mode == "self-driving" else TP.TaxiRoute))
        g.add((node, TP.origin, city(o)))
        g.add((node, TP.destination, city(d)))
        if r["duration"] is not None:
            g.add((node, TP.durationMinutes, Literal(r["duration"], datatype=XSD.integer)))
        if r["km"] is not None:
            g.add((node, TP.distanceKm, Literal(r["km"], datatype=XSD.decimal)))
        if r["cost"] is not None:
            g.add((node, TP.cost, Literal(r["cost"], datatype=XSD.decimal)))

    counts = {
        "cities": len(city_nodes), "attractions": len(attractions),
        "restaurants": len(restaurants), "accommodations": len(accommodations),
        "flights": len(flights), "routes": len(routes), "near_links": n_links,
    }
    return g, counts


# ---------------------------------------------------------------------- main --
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--data", required=True, help="folder with *_ref_info.jsonl files")
    ap.add_argument("--splits", nargs="+", default=["train", "validation"],
                    choices=["train", "validation", "test"])
    ap.add_argument("--city", nargs="*", help="only keep these cities (default: all)")
    ap.add_argument("--near-km", type=float, default=5.0,
                    help="link attractions closer than this (default 5 km)")
    ap.add_argument("--out", default="travel_kg.ttl")
    args = ap.parse_args()

    data = load_records(args.data, args.splits, set(args.city or []))
    *tables, stats = data
    g, counts = build_graph(*tables, near_km=args.near_km)
    g.serialize(destination=args.out, format="turtle")

    print(f"Wrote {args.out}: {len(g):,} triples")
    for k, v in counts.items():
        print(f"  {k:15s} {v:,}")
    print(f"  (trips read: {stats['trips_read']}, flights with none: {stats['flight_none']}, "
          f"routes without valid info: {stats['route_no_info']})")


if __name__ == "__main__":
    main()