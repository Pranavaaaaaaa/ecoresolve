"""Phase-2C data-source sensitivity: CHIRPS v3 native (0.05 deg) vs 1/8 overview episode counts on one originally
passing cell per non-boreal biome (screening only). Usage: python scripts/phase2c_native_vs_overview_check.py"""
import sys; sys.path.insert(0, "scripts")
import pandas as pd, phase2c_global_rescreen as G
r = pd.read_csv("data/processed/global_design/phase2c_rescreen.csv")
p = r[(r.stage2 == "pass") & (r.biome != "boreal")].groupby("biome").head(1)
rows = []
for _, c in p.iterrows():
    sub, nland = G.aggregate_native(G.chirps_native(c.lon, c.lat, 12))
    e = G.episodes(pd.DataFrame(sub, index=G.MONTHS), "native"); e.pop("_spi_mean", None)
    rows.append({"biome": c.biome, "realm": c.realm, "lon": c.lon, "lat": c.lat, "overview_episodes_fu12": c.episodes_fu12,
                 "native_episodes_fu12": e.get("native_episodes_fu12"), "overview_onsets": c.episode_onsets, "native_onsets": e.get("native_onsets")})
    print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv("data/processed/global_design/phase2c_native_vs_overview_check.csv", index=False)
