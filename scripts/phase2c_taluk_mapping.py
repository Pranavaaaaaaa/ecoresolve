"""Phase-2C: map the 31 development blocks to taluks and official agro-climatic zones (protocol section 5).

Zone table: Karnataka Revenue Department / KSNDMC, "Drought vulnerability assessment in Karnataka", Table 1 "Taluks covered
in each of the agro-climatic zone of Karnataka" (report p. 8 = PDF p. 21), downloaded 2026-12-19 from
https://revenue.karnataka.gov.in/uploads/media_to_upload1687368042.pdf (kept under data/raw, git-ignored; transcribed below
for the districts needed here). The table lists the pre-2018 taluk set (176 taluks).
Taluk polygons: geoBoundaries IND ADM3 (gbOpen, simplified; downloaded 2026-12-18; ODbL). These carry the NEWER taluk
set, so taluks created after the table are crosswalked to their parent taluk (documented below; uncertain = flagged).
Assignment: block footprint (64 x 64 Landsat pixels = 1.92 km square, EPSG:32643) intersected with taluk polygons;
area shares reported; a block is 'split' if the largest share < 0.9. IDs and development roles are never changed.
Outputs: reports/phase2c/block_taluk_zone.csv, reports/phase2c/zone_overlap_with_locks.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
from pyproj import Transformer
from shapely import transform as shp_transform
from shapely.geometry import box, shape

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports" / "phase2c"
BLOCK_M = 64 * 30

# Table 1 transcription (districts relevant to development and locked regions). zone numbers as in the table.
TABLE1 = {
    "1 North Eastern Transition": {"Kalaburagi": ["Aland", "Chincholi"], "Bidar": ["Bhalki", "Basavakalyan", "Bidar", "Humnabad", "Aurad"]},
    "2 North Eastern Dry": {"Raichur": ["Raichur", "Deodurga", "Manvi"], "Kalaburagi": ["Afzalpur", "Chitapur", "Kalaburagi", "Jewargi", "Sedam"],
                            "Yadgir": ["Shorapur", "Shahapur", "Yadgir"]},
    "3 Northern Dry": {"Davanagere": ["Harapanahalli"], "Ballari": ["Ballari", "Hagaribommanahalli", "Hadagali", "Hospet", "Kudligi", "Sandur", "Siruguppa"],
                       "Koppal": ["Gangavathi", "Koppal", "Kushtagi", "Yelbarga"], "Raichur": ["Lingsugur", "Sindhnur"],
                       "Belagavi": ["Ramdurg", "Gokak", "Raibag", "Soundatti", "Athani"],
                       "Bagalkote": ["Badami", "Bagalkote", "Hungund", "Jamakhandi", "Mudhol", "Bilgi"],
                       "Vijayapura": ["Basavana Bagewadi", "Vijayapura", "Indi", "Muddebihal", "Sindagi"], "Gadag": ["Ron", "Naragund", "Gadag", "Mundargi"],
                       "Dharwad": ["Navalgund"]},
    "4 Central Dry": {"Tumakuru": ["Madhugiri", "Pavagada", "Koratagere", "Chikkanayakanahalli", "Sira", "Tiptur"],
                      "Chitradurga": ["Chitradurga", "Hiriyur", "Hosadurga", "Holalkere", "Molakalmuru", "Challakere"],
                      "Davanagere": ["Davanagere", "Harihara", "Jagalur"], "Hassan": ["Arasikere"], "Chikkamagaluru": ["Kadur"]},
    "5 Eastern Dry": {"Kolar": ["Bangarapet", "Kolar", "Malur", "Mulbagal", "Srinivaspur"],
                      "Chikkaballapura": ["Bagepalli", "Chikkaballapura", "Chintamani", "Gudibanda", "Gauribidanur", "Sidlaghatta"],
                      "Tumakuru": ["Gubbi", "Tumakuru"]},
    "6 Southern Dry": {"Tumakuru": ["Turuvekere", "Kunigal"], "Chamarajanagar": ["Kollegal", "Chamarajanagar", "Yelandur", "Gundlupet"],
                       "Mysuru": ["K.R. Nagar", "T. Narasipura", "Mysuru", "Nanjangud"]},
}
# geoBoundaries ADM3 name -> Table-1 taluk (spelling variants and post-table taluks with their parent taluk)
CROSSWALK = {
    "Srinivaspur": ("Srinivaspur", "spelling"), "Malur": ("Malur", "same"), "Mulbagal": ("Mulbagal", "same"),
    "KOLAR GOLD FIELD": ("Bangarapet", "new taluk (KGF, carved from Bangarapet)"),
    "Chikkaballapura": ("Chikkaballapura", "same"), "Gauribidanur": ("Gauribidanur", "same"), "Bagepalli": ("Bagepalli", "same"),
    "Gudibanda": ("Gudibanda", "same"), "Chintamani": ("Chintamani", "same"),
    "Gubbi": ("Gubbi", "same"), "Tumakuru": ("Tumakuru", "same"), "Madhugiri": ("Madhugiri", "same"), "Sira": ("Sira", "same"),
    "Hosdurga": ("Hosadurga", "spelling"), "Holalkere": ("Holalkere", "same"), "Molakalmuru": ("Molakalmuru", "same"), "Hiriyur": ("Hiriyur", "same"),
    "Chincholi": ("Chincholi", "same"), "Afzalpur": ("Afzalpur", "same"), "Kalaburagi": ("Kalaburagi", "same"),
    "KAMALAPUR": ("Kalaburagi", "new taluk (carved from Kalaburagi); parent assumed - UNCERTAIN"),
    "Sandur": ("Sandur", "same"), "KURUGODU": ("Ballari", "new taluk (carved from Ballari); parent assumed - UNCERTAIN"),
    "KANAKAGIRI": ("Gangavathi", "new taluk (carved from Gangavathi); parent assumed - UNCERTAIN"),
    "KARATAGI": ("Gangavathi", "new taluk (carved from Gangavathi); parent assumed - UNCERTAIN"),
    "Bangarapet": ("Bangarapet", "same"), "Sidlaghatta": ("Sidlaghatta", "same"), "Chitradurga": ("Chitradurga", "same"),
    "KUKUNOOR": ("Yelbarga", "new taluk (carved from Yelbarga); parent assumed - UNCERTAIN"),
}


def zone_of(taluk):
    for z, dd in TABLE1.items():
        for dist, tl in dd.items():
            if taluk in tl:
                return z, dist
    return None, None


def main() -> int:
    REP.mkdir(parents=True, exist_ok=True)
    g = json.loads((ROOT / "data/raw/boundaries/geoBoundaries-IND-ADM3_simplified.geojson").read_text(encoding="utf-8"))
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
    pilot = pd.read_csv(ROOT / "data/processed/benchmark/pilot_blocks.csv").assign(region="dev_eastern_dry")
    expn = pd.read_csv(ROOT / "data/processed/benchmark_v2/expansion_blocks.csv")
    bl = pd.concat([pilot[["block_id", "region", "district", "x0", "y1", "lon", "lat"]], expn[["block_id", "region", "district", "x0", "y1", "lon", "lat"]]])
    lonmin, latmin, lonmax, latmax = bl.lon.min() - 0.5, bl.lat.min() - 0.5, bl.lon.max() + 0.5, bl.lat.max() + 0.5
    polys = []
    for f in g["features"]:
        s = shape(f["geometry"])
        x0, y0, x1, y1 = s.bounds
        if x1 < lonmin or x0 > lonmax or y1 < latmin or y0 > latmax:
            continue
        polys.append((f["properties"]["shapeName"], shp_transform(s, lambda c: __import__("numpy").column_stack(tr.transform(c[:, 0], c[:, 1])))))
    rows = []
    for b in bl.itertuples():
        fp = box(b.x0, b.y1 - BLOCK_M, b.x0 + BLOCK_M, b.y1)
        shares = sorted(((n, p.intersection(fp).area / fp.area) for n, p in polys if p.intersects(fp)), key=lambda x: -x[1])
        top, share = shares[0] if shares else (None, 0.0)
        tal, note = CROSSWALK.get(top, (None, "NOT IN CROSSWALK"))
        z, zdist = zone_of(tal) if tal else (None, None)
        z2 = [zone_of(CROSSWALK.get(n, (None,))[0])[0] for n, _ in shares[1:]]
        rows.append({"block_id": b.block_id, "dev_group_name": b.region, "district": b.district, "adm3_taluk": top, "share": round(share, 3),
                     "other_taluks": "; ".join(f"{n} {s_:.2f}" for n, s_ in shares[1:]), "table1_taluk": tal, "crosswalk_note": note,
                     "agro_climatic_zone": z, "split_block": share < 0.9, "split_crosses_zone": any(zz != z for zz in z2 if zz),
                     "assignment_uncertain": ("UNCERTAIN" in note) or share < 0.9 or z is None, "role": "development (exposed; unchanged)"})
    out = pd.DataFrame(rows)
    out.to_csv(REP / "block_taluk_zone.csv", index=False)
    # zones shared between development blocks and locked districts (zone-level transfer would not be independent)
    locked = json.loads((ROOT / "configs/phase2c_split_manifest.json").read_text(encoding="utf-8"))["locked_regions"]
    alias = {"Bijapur": "Vijayapura", "Bagalkot": "Bagalkote", "Gadag": "Gadag", "Raichur": "Raichur", "Davanagere": "Davanagere",
             "Mysore": "Mysuru", "Chamarajanagar": "Chamarajanagar", "Kodagu": "Kodagu", "Chikmagalur": "Chikkamagaluru",
             "Shimoga": "Shivamogga", "Uttara Kannada": "Uttara Kannada"}
    ov = []
    for z in sorted(out.agro_climatic_zone.dropna().unique()):
        locked_d = [(reg, d) for reg, v in locked.items() for d in v["districts"] if alias.get(d, d) in TABLE1.get(z, {})]
        ov.append({"agro_climatic_zone": z, "development_blocks": int((out.agro_climatic_zone == z).sum()),
                   "blocks": ",".join(out[out.agro_climatic_zone == z].block_id),
                   "locked_districts_in_same_zone": "; ".join(f"{d} ({reg})" for reg, d in locked_d) or "none",
                   "independent_zone_transfer_possible": not locked_d})
    pd.DataFrame(ov).to_csv(REP / "zone_overlap_with_locks.csv", index=False)
    print(out[["block_id", "dev_group_name", "adm3_taluk", "share", "table1_taluk", "agro_climatic_zone", "split_block", "assignment_uncertain"]].to_string())
    print(pd.DataFrame(ov).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
