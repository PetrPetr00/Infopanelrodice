#!/usr/bin/env python3
"""Z celostátních GTFS (spojenka.cz, obsahuje i DPO) vybere odjezdy ze zastávky
a uloží je po dnech do tt/RRRR-MM-DD.json (malé soubory pro tabuli).
Spouští GitHub Action každou noc – jízdní řády se tak samy aktualizují."""
import csv, io, json, os, sys, zipfile, datetime, unicodedata, urllib.request, collections

URL = os.environ.get("GTFS_URL", "https://www.spojenka.cz/jrdata/jizdnirady-gtfs.zip")
STOP = os.environ.get("STOP_NAME", "Poledníka")         # část názvu zastávky (GTFS: „Ostrava, Dubina, Antonína Poledníka“)
TOWN = os.environ.get("STOP_TOWN", "Ostrava")
DAYS = 8
OUT = "tt"

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return "".join(ch for ch in s if ch.isalnum())

class PrefZip:
    def __init__(self, z, pre): self.z, self.pre = z, pre
    def open(self, n): return self.z.open(self.pre + n)
    def namelist(self): return [n[len(self.pre):] for n in self.z.namelist() if n.startswith(self.pre)]

def rd(z, name):
    import gzip
    if name not in z.namelist() and name + ".gz" in z.namelist():     # stop_times.txt.gz
        with z.open(name + ".gz") as raw, gzip.open(raw) as f:
            yield from csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"))
        return
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"))

def easter(y):
    a=y%19;b=y//100;c=y%100;d=b//4;e=b%4;f=(b+8)//25;g=(b-f+1)//3;h=(19*a+b-d-g+15)%30
    i=c//4;k=c%4;l=(32+2*e+2*i-h-k)%7;m=(a+11*h+22*l)//451;mo=(h+l-7*m+114)//31;da=(h+l-7*m+114)%31+1
    return datetime.date(y,mo,da)

def holiday(d):
    fixed={(1,1),(5,1),(5,8),(7,5),(7,6),(9,28),(10,28),(11,17),(12,24),(12,25),(12,26)}
    if (d.month,d.day) in fixed: return True
    e=easter(d.year); return d in (e-datetime.timedelta(days=2), e+datetime.timedelta(days=1))

def daytype(d):
    if holiday(d): return "svátek"
    return (["pracovní den"] * 5 + ["sobota", "neděle"])[d.weekday()]

def tsec(s):
    h,m,x=s.split(":"); return int(h)*3600+int(m)*60+int(x)

def main():
    path = "gtfs.zip"
    if not os.path.exists(path):
        print("stahuji", URL); urllib.request.urlretrieve(URL, path)
    z = zipfile.ZipFile(path)
    names_ = z.namelist()
    if "stops.txt" not in names_:                       # balík s více datasety → vybrat sloučený (merged)
        inner = sorted([n for n in names_ if n.endswith(".zip")], key=lambda n: ("merged" not in n.lower(), "mhd" not in n.lower(), n))
        st = sorted([n for n in names_ if n.endswith("stops.txt")], key=lambda n: ("mhd" not in n.lower(), "merged" not in n.lower(), n))
        print("obsah balíku:", names_[:40])
        if st:
            pre = st[0][:-len("stops.txt")]
            z = PrefZip(z, pre); print("používám složku", pre)
        elif inner:
            print("používám vnořený", inner[0])
            z = zipfile.ZipFile(io.BytesIO(z.read(inner[0])))
        else:
            sys.exit("v balíku chybí GTFS")
    # 1) zastávka
    want, town = norm(STOP), norm(TOWN)
    stops, names = set(), {}
    for r in rd(z, "stops.txt"):
        names[r["stop_id"]] = r["stop_name"]
        n = norm(r["stop_name"])
        if want in n and (town in n or not town):
            stops.add(r["stop_id"])
    if not stops:                                   # bez názvu města
        for sid, nm in names.items():
            if want in norm(nm): stops.add(sid)
    print("zastávky:", sorted((s, names[s]) for s in stops))
    if not stops: sys.exit("zastávka nenalezena")
    # 2) linky + spoje
    routes = {r["route_id"]: (r.get("route_short_name") or "").strip() for r in rd(z, "routes.txt")}
    trips = {r["trip_id"]: (r["route_id"], r["service_id"], (r.get("trip_headsign") or "").strip(), r.get("direction_id") or "0")
             for r in rd(z, "trips.txt")}
    # 3) stop_times – 1. průchod: odjezdy ze zastávky
    hits = {}
    for r in rd(z, "stop_times.txt"):
        if r["stop_id"] in stops:
            hits[r["trip_id"]] = (int(r["stop_sequence"]), r["departure_time"] or r["arrival_time"], r.get("pickup_type") or "0")
    print("spojů přes zastávku:", len(hits))
    # 2. průchod: poslední zastávka spoje (vyřadit spoje, které tu končí; cíl pro prázdný headsign)
    last, nxt = {}, {}
    for r in rd(z, "stop_times.txt"):
        t = r["trip_id"]
        if t in hits:
            s = int(r["stop_sequence"])
            if t not in last or s > last[t][0]: last[t] = (s, r["stop_id"])
            if s > hits[t][0] and (t not in nxt or s < nxt[t][0]): nxt[t] = (s, r["stop_id"])   # další zastávka = směr
    # 4) kalendář
    cal, exc = {}, collections.defaultdict(dict)
    if "calendar.txt" in z.namelist():
        for r in rd(z, "calendar.txt"):
            cal[r["service_id"]] = (r, r["start_date"], r["end_date"])
    for r in rd(z, "calendar_dates.txt"):
        exc[r["service_id"]][r["date"]] = r["exception_type"]
    def runs(sid, d):
        ds = d.strftime("%Y%m%d")
        e = exc.get(sid, {}).get(ds)
        if e == "1": return True
        if e == "2": return False
        c = cal.get(sid)
        if not c: return False
        r, a, b = c
        return a <= ds <= b and r[["monday","tuesday","wednesday","thursday","friday","saturday","sunday"][d.weekday()]] == "1"
    # 5) výstup po dnech
    os.makedirs(OUT, exist_ok=True)
    from zoneinfo import ZoneInfo
    today = datetime.datetime.now(ZoneInfo("Europe/Prague")).date()
    keep = set()
    for k in range(DAYS):
        d = today + datetime.timedelta(days=k)
        groups = collections.OrderedDict()
        for t, (seq, dep, pick) in hits.items():
            if t not in trips: continue
            rid, sid, head, dirn = trips[t]
            if pick == "1" or (t in last and last[t][0] == seq): continue    # tu jen vystupuje / končí
            if not runs(sid, d): continue
            line = routes.get(rid, "")
            line = line.lstrip("O") if line[:1] == "O" and line[1:].isdigit() else line
            if not head and t in last: head = names.get(last[t][1], "")
            if head.lower().startswith(TOWN.lower() + ","): head = head[len(TOWN) + 1:].strip()
            if "," in head: head = head.split(",")[-1].strip()                     # „Poruba, Vřesinská“ -> „Vřesinská“
            key = (line, names.get(nxt[t][1], "") if t in nxt else dirn)
            g = groups.setdefault(key, {"l": line, "h": collections.Counter(), "t": []})
            g["h"][head] += 1
            g["t"].append(tsec(dep) // 60)
        out = []
        for g in sorted(groups.values(), key=lambda g: (len(g["l"]), g["l"], -sum(g["h"].values()))):
            g["t"].sort()
            out.append({"l": g["l"], "h": [h for h, _ in g["h"].most_common()], "t": g["t"]})
        doc = {"date": d.isoformat(), "type": daytype(d), "stop": STOP, "g": out}
        fn = f"{OUT}/{d.isoformat()}.json"; keep.add(os.path.basename(fn))
        with open(fn, "w", encoding="utf-8") as f: json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        print(fn, doc["type"], [(g["l"], g["h"][:1], len(g["t"])) for g in out])
    for f in os.listdir(OUT):                       # staré dny smazat
        if f.endswith(".json") and f not in keep: os.remove(os.path.join(OUT, f))

if __name__ == "__main__":
    main()
