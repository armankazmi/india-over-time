"""Compute fixed-period comparisons under docs/TWO_DECADES_RUBRICS.md.

This module reads the tidy inputs and writes data/two_decades.json. Question
verdicts and their registry belong to the separate analysis in hypotheses.py.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from statistics import median

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TIDY = ROOT / "data" / "tidy"
OUT = ROOT / "data" / "two_decades.json"

EARLIER = list(range(2005, 2015))
LATER = list(range(2015, 2025))
COVID = (2021, 2022)          # §4 - both fall inside the later window
RECENT_UPDATE = (2025, 2026)  # §1 - displayed separately, never scored
MIN_COVERAGE = 8              # §Amendment 3 - of 10 years, in each window
PEERS = ("CHN", "IDN", "VNM", "BGD", "BRA", "ZAF")

# §3 materiality bands, by unit.
BANDS = {"pp_per_year": 0.5, "pp_of_gdp": 0.5, "pp": 0.5, "index_points": 2.0}


# --------------------------------------------------------------------------- #
# statistics (§2)
# --------------------------------------------------------------------------- #

def _geomean_growth(rates: list[float]) -> float:
    """Geometric mean of annual growth rates, as a percentage."""
    product = 1.0
    for r in rates:
        product *= (1 + r / 100)
    return (product ** (1 / len(rates)) - 1) * 100


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _stdev(values: list[float]) -> float:
    m = _mean(values)
    return (sum((v - m) ** 2 for v in values) / len(values)) ** 0.5


def _sample_stdev(values: list[float]) -> float:
    m = _mean(values)
    return (sum((v - m) ** 2 for v in values) / (len(values) - 1)) ** 0.5


def _ols_slope(series: dict[int, float]) -> float:
    """Ordinary least-squares slope in value units per calendar year."""
    xs = sorted(series)
    x_mean = _mean(xs)
    y_mean = _mean([series[x] for x in xs])
    denominator = sum((x - x_mean) ** 2 for x in xs)
    return sum((x - x_mean) * (series[x] - y_mean) for x in xs) / denominator


def _mean_abs_change(series: dict[int, float]) -> float:
    years = sorted(series)
    return _mean([abs(series[years[i]] - series[years[i - 1]])
                  for i in range(1, len(years))])


def _wgi_trend_direction(slope: float) -> str:
    if slope > 0.25:
        return "Improving"
    if slope < -0.25:
        return "Declining"
    return "Mostly flat"


def _wgi_direction(delta: float) -> str:
    if abs(delta) < 2:
        return "Broadly similar"
    degree = "Notably" if abs(delta) > 5 else "Modestly"
    return f"{degree} {'higher' if delta > 0 else 'lower'}"


def _wgi_consistency(years_above: int) -> str:
    if years_above >= 8:
        return "Consistently higher"
    if years_above >= 6:
        return "Generally higher"
    if years_above >= 4:
        return "Mixed"
    if years_above >= 2:
        return "Generally lower"
    return "Consistently lower"


def _window(series: dict[int, float], years: list[int]) -> dict[int, float]:
    return {y: series[y] for y in years if y in series and series[y] is not None}


# --------------------------------------------------------------------------- #
# labels (§3)
# --------------------------------------------------------------------------- #

def _label(delta: float | None, unit: str) -> str:
    if delta is None:
        return "Not sufficiently comparable"
    if abs(delta) <= BANDS[unit]:
        return "Broadly similar"
    return "Later period higher" if delta > 0 else "Earlier period higher"


def _family_label(labels: list[str]) -> str:
    """Two-thirds rule: a family takes a direction only when at least two thirds
    of its indicators share it; otherwise it is Mixed across indicators."""
    usable = [x for x in labels if x != "Not sufficiently comparable"]
    if not usable:
        return "Not sufficiently comparable"
    for direction in ("Later period higher", "Earlier period higher", "Broadly similar"):
        if sum(1 for x in usable if x == direction) * 3 >= len(usable) * 2:
            return direction
    return "Mixed across indicators"


# --------------------------------------------------------------------------- #
# metric assembly
# --------------------------------------------------------------------------- #

def _fixed_period(series: dict[int, float], stat, unit: str, basis: str,
                  covid_sensitive: bool = True) -> dict:
    """Both windows, the delta, the label, and - for FY metrics - the ex-COVID
    sensitivity result required by §4. Returns None-valued fields when either
    window falls below the registered minimum coverage."""
    e, l = _window(series, EARLIER), _window(series, LATER)
    out = {
        "earlier": {"statistic": None, "n_years": len(e), "years": sorted(e)},
        "later": {"statistic": None, "n_years": len(l), "years": sorted(l)},
        "delta": None, "label": "Not sufficiently comparable",
    }
    if len(e) < MIN_COVERAGE or len(l) < MIN_COVERAGE:
        out["coverage_shortfall"] = (
            f"{len(e)}/10 earlier, {len(l)}/10 later; the registered minimum is "
            f"{MIN_COVERAGE} of 10 in each window")
        return out

    se, sl = stat(list(e.values())), stat(list(l.values()))
    delta = sl - se
    out["earlier"]["statistic"] = round(se, 2)
    out["later"]["statistic"] = round(sl, 2)
    out["delta"] = round(delta, 2)
    out["label"] = _label(delta, unit)

    if covid_sensitive and basis == "FY":
        l_ex = {y: v for y, v in l.items() if y not in COVID}
        sl_ex = stat(list(l_ex.values()))
        delta_ex = sl_ex - se
        label_ex = _label(delta_ex, unit)
        out["sensitivity_ex_covid"] = {
            "excluded_years": [f"FY{y}" for y in COVID],
            "later_statistic": round(sl_ex, 2), "delta": round(delta_ex, 2),
            "label": label_ex, "n_years": len(l_ex),
        }
        out["label_changes_ex_covid"] = label_ex != out["label"]
    return out


def _metric(mid, name, series, *, stat, unit, basis, classification,
            desirable, sources, notes=(), extra_stats=None) -> dict:
    rec = {
        "id": mid, "name": name, "basis": basis, "unit": unit,
        "classification": classification, "desirable_direction": desirable,
        "source_series": list(sources),
    }
    rec.update(_fixed_period(series, stat, unit, basis))
    recent = {y: series[y] for y in RECENT_UPDATE if y in series and series[y] is not None}
    rec["recent_update"] = [{"period": f"{basis}{y}", "value": round(v, 2)}
                            for y, v in sorted(recent.items())]
    rec["recent_update_assessment"] = _latest_movement(series, basis, desirable)
    # The framework requires each card to show the observations behind its
    # summaries, so the underlying annual values travel with the statistic.
    # Window membership is carried per observation - the reader can see which
    # years are scored and which are recent-update context.
    rec["observations"] = [
        {"period": f"{basis}{y}", "value": round(series[y], 2),
         "window": ("earlier" if y in EARLIER else "later" if y in LATER
                    else "recent_update" if y in RECENT_UPDATE else None)}
        for y in sorted(series)
        if y in set(EARLIER) | set(LATER) | set(RECENT_UPDATE)]
    if extra_stats:
        rec["additional_statistics"] = extra_stats
    if notes:
        rec["notes"] = list(notes)
    return rec


def _latest_movement(series: dict[int, float], basis: str,
                     desirable: str | None) -> dict | None:
    """Describe the latest two available values when one is post-window.

    Amendment 9 deliberately calls this a movement, not a trend: two points
    establish direction only. Missing years are never filled.
    """
    available = sorted(
        (int(year), float(value))
        for year, value in series.items()
        if value is not None and int(year) <= max(RECENT_UPDATE))
    if not available or available[-1][0] not in RECENT_UPDATE or len(available) < 2:
        return None
    (from_year, from_value), (to_year, to_value) = available[-2:]
    from_display, to_display = round(from_value, 2), round(to_value, 2)
    delta = round(to_display - from_display, 2)
    if delta == 0:
        classification = "Unchanged"
    elif desirable == "higher":
        classification = "Improving" if delta > 0 else "Declining"
    elif desirable == "lower":
        classification = "Improving" if delta < 0 else "Declining"
    else:
        classification = "Rising" if delta > 0 else "Falling"
    return {
        "from": {"period": f"{basis}{from_year}", "value": from_display},
        "to": {"period": f"{basis}{to_year}", "value": to_display},
        "change": delta,
        "classification": classification,
        "desirable_direction": desirable,
        "method": "latest_two_available_observations",
        "is_fitted_trend": False,
        "changes_fixed_period_result": False,
    }


# --------------------------------------------------------------------------- #
# sources
# --------------------------------------------------------------------------- #

def _hbs(table: str, item: str) -> dict[int, float]:
    df = pd.read_parquet(TIDY / "rbi_hbs_fy.parquet")
    s = df[(df.table == table) & (df.item == item)]
    return {int(r.fy): float(r.value) for r in s.itertuples()}


def _subscription_fiscal(item: str) -> dict[int, float]:
    df = pd.read_parquet(TIDY / "rbi_subscription_fiscal.parquet")
    s = df[(df.item == item) & (df.estimate_status == "actual")]
    return {int(r.fy): float(r.value) for r in s.itertuples()}


def _real_gdp_growth() -> dict[int, float]:
    g = pd.read_parquet(TIDY / "gdp_long.parquet").dropna(subset=["growth_pct"])
    return {int(r.fy): float(r.growth_pct) for r in g.itertuples()}


def _per_capita_gdp_growth() -> dict[int, float]:
    """Constant 2011-12-price per-capita GDP, then annual growth rates.

    §5.2: joins the backseries item (to FY2012) with HBS_T2 (FY2013+), latest
    vintage per year, and reads BOTH item encodings - FY2013 exists only under
    the backtick spelling, which is why Phase A mistook it for a gap.
    """
    nas = pd.read_parquet(TIDY / "mospi_nas_fy.parquet")
    back = nas[(nas.statement == "S2")
               & (nas.item == "At constant (2011-12) prices | Per Capita GDP (₹ )")]
    newer = nas[(nas.statement == "HBS_T2")
                & (nas.item.str.startswith("Per Capita GDP"))]
    levels: dict[int, float] = {int(r.fy): float(r.value) for r in back.itertuples()}
    for r in newer.sort_values("vintage").itertuples():   # latest vintage wins
        levels[int(r.fy)] = float(r.value)
    return {fy: (levels[fy] / levels[fy - 1] - 1) * 100
            for fy in sorted(levels) if fy - 1 in levels}


# Amendment 4(a). CPI-IW is not a continuous index: it resets at these fiscal
# years (1982=100 -> 2001=100, then 2001=100 -> 2016=100). Inflation across a
# base change is undefined without an official linking factor, which this
# project does not have and will not invent, so the transition rates are
# omitted. One reset falls in each window, so the loss is symmetric.
CPI_IW_BASE_RESETS = (2006, 2021)

# Amendment 4(b). RBI's notes to Table 92: capital expenditure for 2002-03 to
# 2004-05 includes NSSF repayments, and 2007-08 includes an allocation for the
# transfer of the RBI's SBI stake. Within the comparison span that is FY2005 and
# FY2008 - accounting transfers, not investment, both in the earlier window.
CAPEX_ONE_OFF_YEARS = (2005, 2008)


def _cpi_iw_inflation() -> dict[int, float]:
    """Annual inflation computed only within a continuous base segment."""
    idx = _hbs("cpi_annual", "IW")
    return {fy: (idx[fy] / idx[fy - 1] - 1) * 100
            for fy in sorted(idx)
            if fy - 1 in idx and fy not in CPI_IW_BASE_RESETS}


def _ratio(num_tbl, num_item, den_tbl, den_item) -> dict[int, float]:
    n, d = _hbs(num_tbl, num_item), _hbs(den_tbl, den_item)
    return {fy: n[fy] / d[fy] * 100 for fy in sorted(n) if fy in d and d[fy]}


# --------------------------------------------------------------------------- #
# peer comparison (§2, Amendment 3)
# --------------------------------------------------------------------------- #

PEER_INDICATORS = [
    ("NY.GDP.MKTP.KD.ZG", "higher"), ("FP.CPI.TOTL.ZG", "lower"),
    ("NV.IND.MANF.ZS", "higher"), ("SL.UEM.TOTL.ZS", "lower"),
    ("SH.XPD.GHED.GD.ZS", "higher"), ("SE.XPD.TOTL.GD.ZS", "higher"),
    ("GGXWDG_NGDP", "lower"), ("GGXCNL_NGDP", "higher"), ("BCA_NGDPD", None),
]
PEER_EXCLUDED = {
    "GC.TAX.TOTL.GD.ZS": "incomplete later-window and peer coverage",
    "EG.ELC.RNEW.ZS": "incomplete later-window coverage",
}


def _period_mean(series: dict[int, float], years: list[int]) -> float | None:
    w = _window(series, years)
    if len(w) < MIN_COVERAGE:
        return None
    return _mean(list(w.values()))


def _peer_metric(metrics: dict, mid: str, desirable: str | None) -> dict:
    m = metrics[mid]
    def as_map(iso):
        return {int(r[0]): float(r[1]) for r in m["series"].get(iso, []) if r[1] is not None}
    india = as_map("IND")
    rec = {"id": f"peer_{mid}", "name": m["name"], "basis": "CY", "unit": "pp",
           "classification": "Directly comparable", "desirable_direction": desirable,
           "source_series": [m.get("series_id", mid)],
           "metric_unit": m.get("unit")}
    windows = {}
    peer_maps = {p: as_map(p) for p in PEERS}
    eligible = all(
        _period_mean(peer_maps[p], years) is not None
        for p in PEERS for years in (EARLIER, LATER)
    )
    for tag, years in (("earlier", EARLIER), ("later", LATER)):
        india_mean = _period_mean(india, years)
        peer_means = ([_period_mean(peer_maps[p], years) for p in PEERS]
                      if eligible else [])
        peer_median = median(peer_means) if peer_means else None
        windows[tag] = {
            "india_mean": None if india_mean is None else round(india_mean, 2),
            "peer_median_mean": None if peer_median is None else round(peer_median, 2),
            "india_minus_peer_median": (
                None if india_mean is None or peer_median is None
                else round(india_mean - peer_median, 2)),
            "peers_used": list(PEERS) if eligible else [],
            "peer_coverage": {
                p: len(_window(peer_maps[p], years)) for p in PEERS
            },
            "n_years": len(_window(india, years)),
            "years": sorted(_window(india, years)),
        }
    rec["earlier"], rec["later"] = windows["earlier"], windows["later"]
    # Observations behind the summaries: India's own level and the peer-group
    # median level, year by year, so the card can show what the changes are made of.
    peer_level_maps = list(peer_maps.values())
    rec["observations"] = []
    for y in sorted(set(EARLIER) | set(LATER)):
        vals = [m[y] for m in peer_level_maps if y in m]
        if y in india or vals:
            rec["observations"].append({
                "period": f"CY{y}",
                "india": round(india[y], 2) if y in india else None,
                "peer_median": round(median(vals), 2) if vals else None,
                "window": "earlier" if y in EARLIER else "later",
            })
    a, b = windows["earlier"]["india_minus_peer_median"], windows["later"]["india_minus_peer_median"]
    if a is None or b is None:
        rec["delta"], rec["label"] = None, "Not sufficiently comparable"
    else:
        rec["delta"] = round(b - a, 2)
        rec["label"] = _label(b - a, "pp")
    # Recent-update observations, held outside the windows like every other metric.
    peer_maps_recent = peer_level_maps
    rec["recent_update"] = []
    for y in RECENT_UPDATE:
        vals = [m[y] for m in peer_maps_recent if y in m]
        if y in india or vals:
            rec["recent_update"].append({
                "period": f"CY{y}",
                "value": round(india[y], 2) if y in india else None,
                "peer_median": round(median(vals), 2) if vals else None})
    rec["recent_update_assessment"] = _latest_movement(
        india, "CY", desirable)
    rec["comparison_method"] = "window_mean_relative_to_fixed_six_peer_median"
    rec["reading"] = (
        "Compares India's ten-year mean with the median of the same six peers' "
        "ten-year country means in each window, then compares those two relative "
        "gaps. Every peer must meet the 8-of-10 coverage rule in both windows; none "
        "is silently dropped. It answers whether India's average position relative "
        "to peers changed between decades, not whether India improved. The peer "
        "median is a reference, not a target.")
    return rec


def _wgi_metric(metrics: dict, mid: str) -> dict:
    m = metrics[mid]
    rows = {int(r[0]): r for r in m["series"].get("IND", [])
            if r[1] is not None and len(r) >= 5 and r[2] is not None and r[3] is not None}
    india = {year: float(row[1]) for year, row in rows.items()}
    rec = _metric(f"wgi_{mid.split('_')[-1]}", m["name"], india, stat=_mean,
                  unit="index_points", basis="CY", classification="Directly comparable",
                  desirable="higher", sources=[m.get("series_id", mid)])

    # Amendments 7-8: the annual point estimate, its published 90% interval,
    # and the underlying source count travel together. The annual intervals
    # remain annual: no confidence interval for a dashboard-calculated decade
    # mean is inferred.
    rec["observations"] = [
        {"period": f"CY{year}", "value": round(float(row[1]), 2),
         "lower": round(float(row[2]), 2), "upper": round(float(row[3]), 2),
         "source_count": int(row[4]) if row[4] is not None else None,
         "window": "earlier" if year in EARLIER else "later" if year in LATER else None}
        for year, row in sorted(rows.items()) if year in set(EARLIER) | set(LATER)
    ]
    for tag, years in (("earlier", EARLIER), ("later", LATER)):
        w = _window(india, years)
        if len(w) >= MIN_COVERAGE:
            ys = sorted(w)
            rec[tag]["endpoints"] = {"first_year": ys[0], "first": round(w[ys[0]], 2),
                                     "last_year": ys[-1], "last": round(w[ys[-1]], 2)}
            slope = _ols_slope(w)
            fitted_change = slope * (ys[-1] - ys[0])
            rec[tag]["trend"] = {
                "slope_points_per_year": round(slope, 2),
                "fitted_change_points": round(fitted_change, 2),
                "direction": _wgi_trend_direction(slope),
            }
            values = list(w.values())
            rec[tag]["observed_annual_variation"] = {
                "sample_stdev": round(_sample_stdev(values), 2),
                "mean_abs_year_to_year_change": round(_mean_abs_change(w), 2),
            }
            rec[tag]["median"] = round(median(values), 2)
            lower = [float(rows[year][2]) for year in ys]
            upper = [float(rows[year][3]) for year in ys]
            rec[tag]["annual_uncertainty"] = {
                "average_interval_width": round(
                    _mean([hi - lo for lo, hi in zip(lower, upper)]), 2),
                "interval": "annual 90% confidence interval",
            }
            source_counts = [float(rows[year][4]) for year in ys if rows[year][4] is not None]
            rec[tag]["source_coverage"] = {
                "average": round(_mean(source_counts), 1),
                "minimum": int(min(source_counts)),
                "maximum": int(max(source_counts)),
            }

    rec["median_delta"] = round(rec["later"]["median"] - rec["earlier"]["median"], 2)
    rec["direction_classification"] = _wgi_direction(rec["delta"])
    earlier_mean = rec["earlier"]["statistic"]
    later_values = [india[year] for year in LATER]
    years_above = sum(value > earlier_mean for value in later_values)
    years_below = sum(value < earlier_mean for value in later_values)
    rec["consistency"] = {
        "later_years_above_earlier_mean": years_above,
        "later_years_below_earlier_mean": years_below,
        "later_years_equal_earlier_mean": len(later_values) - years_above - years_below,
        "later_years_above_earlier_maximum": sum(
            value > max(india[year] for year in EARLIER) for value in later_values),
        "classification": _wgi_consistency(years_above),
        "is_significance_test": False,
    }

    baseline_years = EARLIER[:3]
    recent_years = LATER[-3:]
    baseline_mean = _mean([india[year] for year in baseline_years])
    recent_mean = _mean([india[year] for year in recent_years])
    rec["three_year_endpoint_comparison"] = {
        "baseline_years": baseline_years,
        "baseline_mean": round(baseline_mean, 2),
        "recent_years": recent_years,
        "recent_mean": round(recent_mean, 2),
        "delta": round(recent_mean - baseline_mean, 2),
        "is_formal_statistical_test": False,
    }

    anchor_earlier, anchor_later = rows[2014], rows[2024]
    overlaps = not (
        float(anchor_later[2]) > float(anchor_earlier[3])
        or float(anchor_later[3]) < float(anchor_earlier[2]))
    point_direction = "higher" if anchor_later[1] > anchor_earlier[1] else "lower"
    uncertainty_classification = (
        "Overlapping annual uncertainty" if overlaps else "Clear annual separation")
    if overlaps:
        anchor_interpretation = (
            f"The 2024 point estimate was {point_direction}, but the published 2014 "
            "and 2024 annual 90% intervals overlap; WGI does not establish a meaningful "
            "difference between those anchor-year estimates.")
    else:
        anchor_interpretation = (
            f"The 2024 point estimate was {point_direction}, and the published 2014 "
            "and 2024 annual 90% intervals do not overlap, supporting a meaningful "
            "difference between those anchor-year estimates under WGI guidance.")
    rec["anchor_uncertainty"] = {
        "earlier": {"year": 2014, "score": round(float(anchor_earlier[1]), 2),
                    "lower": round(float(anchor_earlier[2]), 2),
                    "upper": round(float(anchor_earlier[3]), 2)},
        "later": {"year": 2024, "score": round(float(anchor_later[1]), 2),
                  "lower": round(float(anchor_later[2]), 2),
                  "upper": round(float(anchor_later[3]), 2)},
        "intervals_overlap": overlaps,
        "classification": uncertainty_classification,
        "interpretation": anchor_interpretation,
        "method": "published_annual_2014_vs_2024_interval_overlap",
        "is_decade_mean_confidence_interval": False,
    }
    direction_text = rec["direction_classification"].lower()
    consistency_text = rec["consistency"]["classification"].lower()
    rec["overall_interpretation"] = (
        f"The published score was {direction_text} in CY2015–24 and "
        f"{consistency_text} across its annual observations. {anchor_interpretation}")
    rec["uncertainty_qualification"] = (
        "The shaded area is the World Bank's published 90% confidence interval "
        "around each annual governance score. It represents uncertainty in that "
        "country-year estimate; it is not the range of observed outcomes and is "
        "not a confidence interval for either decade average.")
    return rec


# --------------------------------------------------------------------------- #
# build
# --------------------------------------------------------------------------- #

def _ratios_with_endpoints(rec: dict, series: dict[int, float]) -> dict:
    """§2 requires ratio metrics to publish start-to-end change as well as the mean."""
    for tag, years in (("earlier", EARLIER), ("later", LATER)):
        w = _window(series, years)
        if len(w) >= MIN_COVERAGE:
            ys = sorted(w)
            rec[tag]["start"] = round(w[ys[0]], 2)
            rec[tag]["end"] = round(w[ys[-1]], 2)
            rec[tag]["start_to_end_change"] = round(w[ys[-1]] - w[ys[0]], 2)
    return rec


def compute() -> dict:
    metrics: list[dict] = []

    # --- growth series (§2: geometric mean annual growth) ---
    metrics.append(_metric(
        "real_gdp_growth", "Real GDP growth", _real_gdp_growth(),
        stat=_geomean_growth, unit="pp_per_year", basis="FY",
        classification="Directly comparable", desirable="higher",
        sources=["mospi_nas.gdp_long_stitched"],
        notes=["A growth rate, so it may cross the 2011-12 to 2022-23 base transition "
               "under the splice rule registered for E1. No constant-price level is joined."]))
    metrics.append(_metric(
        "real_per_capita_gdp_growth", "Real per-capita GDP growth", _per_capita_gdp_growth(),
        stat=_geomean_growth, unit="pp_per_year", basis="FY",
        classification="Comparable with a documented official bridge", desirable="higher",
        sources=["mospi_nas.backseries_key_aggregates"],
        notes=["Constant 2011-12 prices throughout, joining the backseries item (to FY2012) "
               "with HBS Table 2 (FY2013+), latest vintage per year. Both item encodings are "
               "read: FY2013 exists only under the second one."]))

    # --- rates and ratios (§2: ten-year mean and start-to-end change) ---
    for mid, name, item in [
        ("fiscal_deficit_pct_gdp", "Union gross fiscal deficit", "Gross Fiscal Deficit"),
        ("revenue_deficit_pct_gdp", "Union revenue deficit", "Revenue Deficit"),
        ("primary_deficit_pct_gdp", "Union gross primary deficit", "Gross Primary Deficit"),
    ]:
        s = _hbs("centre_fiscal_ratios", item)
        rec = _metric(mid, f"{name} (% of GDP)", s, stat=_mean, unit="pp_of_gdp", basis="FY",
                      classification="Comparable with a documented official bridge",
                      desirable="lower", sources=["rbi_hbs.centre_fiscal_ratios"],
                      notes=["RBI's published ratio. Each year uses the GDP measure current when "
                             "it was published, so the series spans successive base revisions - "
                             "the 2004-05 to 2011-12 revision falls between the two windows. "
                             "Comparable with contemporaneous official reporting; the "
                             "cross-window comparison is bridged, not direct."])
        metrics.append(_ratios_with_endpoints(rec, s))

    interest = _subscription_fiscal("Interest payments")
    revenue = _subscription_fiscal("Revenue receipts")
    s = {year: value / revenue[year] * 100 for year, value in interest.items() if year in revenue}
    rec = _metric("interest_to_revenue", "Interest payments as % of revenue receipts", s,
                  stat=_mean, unit="pp", basis="FY", classification="Directly comparable",
                  desirable="lower",
                  sources=["rbi_subscription.fiscal"],
                  notes=["A ratio of two rupee aggregates, so no GDP denominator is involved and "
                         "no base revision touches it."])
    metrics.append(_ratios_with_endpoints(rec, s))

    capital = _subscription_fiscal("Capital expenditure")
    expenditure = _subscription_fiscal("Total expenditure")
    s = {year: value / expenditure[year] * 100 for year, value in capital.items() if year in expenditure}
    rec = _metric("capex_share", "Capital expenditure as % of total expenditure", s,
                  stat=_mean, unit="pp", basis="FY", classification="Directly comparable",
                  desirable="higher", sources=["rbi_subscription.fiscal"],
                  notes=["A ratio of two rupee aggregates; no GDP denominator involved.",
                         "RBI's notes to Table 92 record one-off items inside the earlier window: "
                         "NSSF repayments up to FY2005, and an allocation in FY2008 for the "
                         "transfer of the Reserve Bank's SBI stake. Both are accounting transfers "
                         "rather than public investment, and both raise the earlier window's "
                         "average. The primary result keeps them as officially recorded; the "
                         "sensitivity below excludes them (Amendment 4b)."])
    rec = _ratios_with_endpoints(rec, s)
    # Documented-one-off sensitivity, same pattern §4 requires for COVID.
    e_ex = {y: v for y, v in _window(s, EARLIER).items() if y not in CAPEX_ONE_OFF_YEARS}
    l_ex = _window(s, LATER)
    if len(e_ex) >= MIN_COVERAGE and len(l_ex) >= MIN_COVERAGE:
        se_ex, sl_ex = _mean(list(e_ex.values())), _mean(list(l_ex.values()))
        label_ex = _label(sl_ex - se_ex, "pp")
        rec["sensitivity_documented_one_offs"] = {
            "excluded_years": [f"FY{y}" for y in CAPEX_ONE_OFF_YEARS],
            "reason": "NSSF repayments (to FY2005) and the FY2008 RBI/SBI stake transfer, "
                      "per RBI's own notes to Table 92",
            "earlier_statistic": round(se_ex, 2), "later_statistic": round(sl_ex, 2),
            "delta": round(sl_ex - se_ex, 2), "label": label_ex,
            "n_years_earlier": len(e_ex),
        }
        rec["label_changes_excluding_one_offs"] = label_ex != rec["label"]
    metrics.append(rec)

    # --- inflation (§2: mean, median and volatility) ---
    infl = _cpi_iw_inflation()
    rec = _metric("cpi_iw_inflation", "Inflation, CPI for industrial workers", infl,
                  stat=_mean, unit="pp", basis="FY", classification="Directly comparable",
                  desirable="lower", sources=["rbi_hbs.cpi_annual"],
                  notes=["CPI-IW is the only consistent measure spanning both windows. It is an "
                         "industrial-worker basket, NOT the CPI-Combined headline: no CPI-C "
                         "observation exists before 2012, so CPI-C cannot support this comparison."])
    for tag, years in (("earlier", EARLIER), ("later", LATER)):
        w = _window(infl, years)
        if len(w) >= MIN_COVERAGE:
            vals = list(w.values())
            rec[tag]["median"] = round(median(vals), 2)
            rec[tag]["volatility_stdev"] = round(_stdev(vals), 2)
    metrics.append(rec)

    # --- index scores and peers (CY) ---
    bench = json.loads((ROOT / "data" / "benchmarks.json").read_text())["metrics"]
    wgi = [_wgi_metric(bench, mid) for mid in bench if mid.startswith("GOV_WGI")]
    peers = [_peer_metric(bench, mid, d) for mid, d in PEER_INDICATORS if mid in bench]
    metrics.extend(wgi + peers)

    # Amendment 5: a family label is published only when every indicator shares one
    # stated desirable direction. WGI qualifies (all higher-is-better); the peer set
    # does not - rolling opposite-signed meanings into one direction would be the
    # composite score the framework forbids.
    families = [
        {"id": "wgi", "name": "Worldwide Governance Indicators (six dimensions)",
         "rule": "two-thirds of indicators must share a direction",
         "shared_desirable_direction": "higher",
         "members": [m["id"] for m in wgi], "label": _family_label([m["label"] for m in wgi])},
        {"id": "peer_set", "name": "Peer comparison (fixed group: China, Indonesia, Vietnam, "
                                   "Bangladesh, Brazil, South Africa)",
         "shared_desirable_direction": None, "label": None,
         "rule": "No family label. Its indicators do not share one desirable direction — "
                 "'Earlier period higher' means India improved relative to peers on inflation "
                 "and worsened on GDP growth, and the current account has no desirable "
                 "direction at all. Read the per-indicator labels beside their own directions.",
         "members": [m["id"] for m in peers]},
    ]

    return {
        "generated": date.today().isoformat(),
        "rules": "docs/TWO_DECADES_RUBRICS.md",
        "framework": "docs/TWO_DECADES_REVIEW.md",
        "periods": {
            "earlier": {"label": "FY2005-FY2014", "years": EARLIER},
            "later": {"label": "FY2015-FY2024", "years": LATER},
            "recent_update_excluded": list(RECENT_UPDATE),
            "covid_years_in_later_window": list(COVID),
        },
        "rules_summary": {
            "minimum_coverage_years_per_window": MIN_COVERAGE,
            "materiality_bands": BANDS,
            "peer_group": list(PEERS),
            "no_composite_score": "This section publishes no overall score. Metrics are not "
                                  "weighted and pillars are not aggregated.",
            "higher_is_not_better": "Each metric states its desirable direction independently of "
                                    "its comparison label.",
            "recent_update_movement": "When a post-2024 value exists, compare the latest two "
                                      "available observations and classify direction against the "
                                      "metric's desirable direction. This is not a fitted trend and "
                                      "does not alter the fixed-period result.",
        },
        "metrics": metrics,
        "families": families,
        "context_only": [
            {"id": "nfhs_nutrition", "reason": "NFHS-3 fieldwork (Dec 2005-Aug 2006) is the only "
             "round inside the earlier window, so within-window change cannot be measured."},
            {"id": "parliamentary_scrutiny", "reason": "Only the 15th Lok Sabha falls in the "
             "earlier window; the 14th is not ingested."},
            {"id": "institutional_capacity", "reason": "Endpoint pairs only, earliest 2014."},
            {"id": "imf_weo_general_government_debt_india", "reason": "Not India's own Union "
             "series; context only as an India debt level. Admitted separately as a peer indicator."},
        ],
        "unavailable": [
            {"id": "tax_to_gdp", "reason": "The project has no long current-price GDP series; "
             "deriving it against a constant-price denominator is forbidden."},
            *[{"id": f"peer_{k}", "reason": f"Below the registered minimum coverage: {v}."}
              for k, v in PEER_EXCLUDED.items()],
        ],
    }


def main() -> None:
    result = compute()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    scored = [m for m in result["metrics"] if m["label"] != "Not sufficiently comparable"]
    print(f"two_decades: {len(scored)} scored metrics, "
          f"{len(result['metrics']) - len(scored)} not sufficiently comparable")
    for f in result["families"]:
        print(f"  family {f['id']}: {f['label'] or 'no family label (mixed desirable directions)'}")


if __name__ == "__main__":
    main()
