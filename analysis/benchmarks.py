"""Precompute the peer-benchmark JSON (SCOPE §4) consumed by the dashboard's
PeerToggle charts: per benchmark metric, one compact series per country plus
the LMIC reference. Values rounded to 2dp; deterministic ordering."""
from __future__ import annotations

import pandas as pd

from pipeline import catalog

TIDY = catalog.ROOT / "data" / "tidy"
OUT = catalog.ROOT / "data" / "benchmarks.json"

# indicator -> (friendly name, unit, source tag)
WDI_METRICS = {
    "NY.GDP.MKTP.KD.ZG": ("GDP growth", "% y/y, constant prices", "wdi"),
    "FP.CPI.TOTL.ZG": ("CPI inflation", "% y/y", "wdi"),
    "SL.UEM.TOTL.ZS": ("Unemployment rate (ILO modeled)", "% of labour force", "wdi"),
    "SH.XPD.GHED.GD.ZS": ("Government health expenditure", "% of GDP", "wdi"),
    "SE.XPD.TOTL.GD.ZS": ("Government education expenditure", "% of GDP", "wdi"),
    "NV.IND.MANF.ZS": ("Manufacturing share of GDP", "% of GDP", "wdi"),
    "GC.TAX.TOTL.GD.ZS": ("Tax revenue", "% of GDP", "wdi"),
    "EG.ELC.RNEW.ZS": ("Renewable electricity output share", "% of generation", "wdi"),
    # Fifth pillar (docs/SCOPE.md §7.1). Modelled population-weighted exposure,
    # never a monitoring reading; the CPCB station network stays an open gap.
    "EN.ATM.PM25.MC.M3": ("PM2.5 exposure", "micrograms per cubic metre", "wdi"),
}
WGI_METRICS = {
    "GOV_WGI_CC.SC": "WGI: Control of Corruption",
    "GOV_WGI_GE.SC": "WGI: Government Effectiveness",
    "GOV_WGI_PV.SC": "WGI: Political Stability",
    "GOV_WGI_RQ.SC": "WGI: Regulatory Quality",
    "GOV_WGI_RL.SC": "WGI: Rule of Law",
    "GOV_WGI_VA.SC": "WGI: Voice and Accountability",
}
WEO_METRICS = {
    "GGXWDG_NGDP": ("General government gross debt", "% of GDP", "weo"),
    "GGXCNL_NGDP": ("General government net lending/borrowing", "% of GDP", "weo"),
    "BCA_NGDPD": ("Current account balance", "% of GDP", "weo"),
}


def _series_block(df: pd.DataFrame, value_cols: list[str]) -> dict:
    out = {}
    for iso3, grp in df.groupby("iso3"):
        grp = grp.sort_values("year")
        rows = [[int(r.year)] + [None if pd.isna(getattr(r, c)) else round(float(getattr(r, c)), 2)
                                 for c in value_cols]
                for r in grp.itertuples() if pd.notna(r.value)]
        if rows:
            out[iso3] = rows
    return out


def build() -> dict:
    wdi = pd.read_parquet(TIDY / "benchmarks_wdi.parquet")
    weo = pd.read_parquet(TIDY / "benchmarks_weo.parquet")
    metrics = {}
    for ind, (name, unit, src) in sorted(WDI_METRICS.items()):
        sub = wdi[wdi.indicator == ind]
        metrics[ind] = {"name": name, "unit": unit, "source": src,
                        "series_id": f"wdi.{ind}",
                        "columns": ["year", "value"],
                        "series": _series_block(sub, ["value"])}
    for ind, name in sorted(WGI_METRICS.items()):
        sub = wdi[wdi.indicator == ind]
        metrics[ind] = {"name": name, "unit": "governance score (0-100)", "source": "wdi",
                        "series_id": f"wdi.{ind}",
                        "columns": ["year", "value", "value_lb", "value_ub", "source_count"],
                        "series": _series_block(
                            sub, ["value", "value_lb", "value_ub", "source_count"])}
    for ind, (name, unit, src) in sorted(WEO_METRICS.items()):
        sub = weo[weo.indicator == ind].copy()
        metrics[ind] = {"name": name, "unit": unit, "source": src,
                        "series_id": f"weo.{ind}",
                        "columns": ["year", "value"],
                        "series": _series_block(sub, ["value"]),
                        "projection_from": int(sub[sub.projection].year.min())
                        if sub.projection.any() else None}
    return {"peer_set": ["CHN", "IDN", "VNM", "BGD", "BRA", "ZAF"],
            "reference": "XN (lower-middle-income average)",
            "metrics": metrics}
