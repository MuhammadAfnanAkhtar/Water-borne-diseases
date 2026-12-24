"""Synthetic weekly case-count generator for the Pakistan demo (PURE PYTHON, no Django).

Everything produced here is SYNTHETIC. The generator is deterministic (``random.Random(2026)``) for a
given ``today`` and contains:

* a seasonal + endemicity model (province / district specific),
* injected outbreak scenarios anchored to the latest complete week so the alert engine has real
  signals to find (``SCENARIOS``),
* :func:`simulate_alerts`, a pure-python replica of the engine's v1-threshold maths used to
  calibrate the demo (and available to unit tests).

Week indices: ``0 .. N_COMPLETE-1`` are complete Monday-Sunday weeks (the last one is the "latest
complete week", offset 0); index ``N_COMPLETE`` is the current, still-open week.
"""
import datetime
import math
import random

from .pakistan_data import DEMO_RULES, DISTRICTS, DISEASES, FACILITIES

N_COMPLETE = 52
SEED = 2026

# disease: (peak day-of-year, kappa (seasonal sharpness), {province: peak cases per million per week},
#           p_confirmed, p_hospitalised, p_death)
DISEASE_MODEL = {
    "DENGUE": (298, 1.0, {"PB": 9, "SD": 7, "KP": 6, "BA": 0.8, "IC": 10, "AJ": 2, "GB": 0.05}, 0.55, 0.30, 0.004),
    "MALARIA": (270, 0.8, {"PB": 2.5, "SD": 9, "KP": 5, "BA": 14, "IC": 0.8, "AJ": 0.6, "GB": 0.1}, 0.70, 0.08, 0.002),
    "TYPHOID": (205, 0.7, {"PB": 8, "SD": 12, "KP": 7, "BA": 6, "IC": 6, "AJ": 3, "GB": 2}, 0.35, 0.12, 0.003),
    "AWD": (215, 0.7, {"PB": 25, "SD": 35, "KP": 24, "BA": 28, "IC": 15, "AJ": 12, "GB": 14}, 0.10, 0.08, 0.002),
    "MEASLES": (75, 0.9, {"PB": 4, "SD": 6, "KP": 7, "BA": 7, "IC": 2, "AJ": 1.5, "GB": 1}, 0.40, 0.15, 0.006),
    "AFP": (230, 0.3, {"PB": 0.016, "SD": 0.02, "KP": 0.03, "BA": 0.025, "IC": 0.01, "AJ": 0.006, "GB": 0.006}, 0.02, 0.90, 0.02),
    "CCHF": (175, 1.0, {"PB": 0.14, "SD": 0.04, "KP": 0.25, "BA": 0.6, "IC": 0.08, "AJ": 0.02, "GB": 0.02}, 0.60, 0.90, 0.15),
    "ILI": (20, 0.7, {"PB": 30, "SD": 28, "KP": 30, "BA": 26, "IC": 34, "AJ": 24, "GB": 28}, 0.05, 0.03, 0.0005),
    "HEPE": (235, 0.7, {"PB": 2.5, "SD": 4, "KP": 2.5, "BA": 2, "IC": 1.5, "AJ": 1, "GB": 0.8}, 0.30, 0.15, 0.01),
    "CL": (20, 0.7, {"PB": 0.8, "SD": 0.6, "KP": 3.5, "BA": 6.0, "IC": 0.2, "AJ": 0.5, "GB": 0.3}, 0.70, 0.01, 0.0),
}

# (district, disease) -> multiplier on the provincial rate (local endemicity)
DISTRICT_MULT = {
    ("SD-THR", "MALARIA"): 1.6, ("SD-DDU", "MALARIA"): 1.4, ("PB-DGK", "MALARIA"): 2.2, ("KP-BNU", "MALARIA"): 1.8,
    ("KP-DIK", "MALARIA"): 1.8, ("BA-KEC", "MALARIA"): 1.0, ("BA-NSR", "MALARIA"): 1.3,
    ("KP-SWT", "MALARIA"): 0.3, ("KP-ATD", "MALARIA"): 0.2, ("PB-RWP", "MALARIA"): 0.5,
    ("KP-SWT", "CL"): 1.5, ("BA-QTA", "CL"): 1.4, ("SD-KHI", "DENGUE"): 0.9,
    ("GB-GIL", "DENGUE"): 0.0, ("GB-SKD", "DENGUE"): 0.0, ("GB-GIL", "MALARIA"): 0.0, ("GB-SKD", "MALARIA"): 0.0,
    ("PB-RWP", "CCHF"): 1.2, ("KP-PEW", "CCHF"): 1.4, ("BA-ZHB", "CCHF"): 2.0, ("BA-KHZ", "CCHF"): 1.3,
    ("SD-DDU", "AWD"): 1.1, ("SD-DDU", "TYPHOID"): 1.0,
}

# ---- outbreak scenarios -----------------------------------------------------------------------
# offsets are weeks back from the latest complete week (0 = latest). ``mult`` multiplies the expected
# value, ``target`` fixes the district total. ``status_hint`` documents the intended fate of the alerts.
SCENARIOS = [
    # --- recent (live) signals ------------------------------------------------------------
    {"disease": "MEASLES", "districts": ["KP-BNU"], "mult": {2: 1.3, 1: 2.8, 0: 4.5}, "label": "Measles cluster in Bannu"},
    {"disease": "ILI", "districts": ["PB-LHE", "PB-FSD"], "mult": {2: 1.1, 1: 1.45, 0: 1.95}, "label": "ILI surge in central Punjab"},
    {"disease": "TYPHOID", "districts": ["SD-HYD"], "mult": {2: 1.1, 1: 1.55, 0: 2.2}, "label": "Typhoid (XDR) rise in Hyderabad"},
    {"disease": "DENGUE", "districts": ["PB-RWP"], "target": {2: 36, 1: 62, 0: 165}, "label": "Late dengue wave in Rawalpindi"},
    {"disease": "DENGUE", "districts": ["IC-ISB"], "mult": {1: 1.7, 0: 3.2}, "label": "Dengue rise in Islamabad"},
    {"disease": "AWD", "districts": ["SD-DDU"], "mult": {1: 1.35, 0: 2.6}, "label": "AWD / cholera cluster in Dadu"},
    {"disease": "CCHF", "districts": ["BA-QTA"], "target": {1: 3, 0: 6}, "label": "CCHF cluster around Quetta"},
    {"disease": "CCHF", "districts": ["BA-KHZ"], "target": {0: 3}, "label": "CCHF cases in Khuzdar"},
    {"disease": "CL", "districts": ["BA-KEC"], "mult": {1: 1.3, 0: 3.2}, "label": "Leishmaniasis rise in Turbat"},
    {"disease": "HEPE", "districts": ["SD-SKR"], "mult": {1: 2.0, 0: 5.0}, "label": "Hepatitis E rise in Sukkur"},
    {"disease": "AFP", "districts": ["KP-PEW", "KP-BNU"], "target": {0: 2}, "label": "AFP cases reported (Peshawar, Bannu)"},
    # --- older surges (will end as RESOLVED / DISMISSED) ------------------------------------
    {"disease": "MALARIA", "districts": ["SD-DDU"], "mult": {11: 2.2, 10: 3.2, 9: 1.5}, "label": "Post-flood malaria in Dadu"},
    {"disease": "DENGUE", "districts": ["PB-LHE"], "mult": {8: 1.45, 7: 1.9}, "label": "Dengue peak in Lahore"},
    {"disease": "TYPHOID", "districts": ["SD-KHI"], "mult": {6: 1.7, 5: 1.3}, "label": "Typhoid rise in Karachi"},
    {"disease": "AWD", "districts": ["SD-LRK"], "mult": {12: 2.0, 11: 1.5}, "label": "AWD cluster in Larkana"},
    {"disease": "MEASLES", "districts": ["BA-QTA"], "mult": {8: 3.5, 7: 3.0}, "label": "Measles outbreak in Quetta"},
    {"disease": "MALARIA", "districts": ["BA-KEC"], "mult": {10: 2.5, 9: 1.4}, "label": "Malaria rise in Turbat"},
]


def _scenario_index():
    mult, target = {}, {}
    for sc in SCENARIOS:
        for d in sc["districts"]:
            for off, m in sc.get("mult", {}).items():
                mult[(d, sc["disease"], off)] = m
            for off, t in sc.get("target", {}).items():
                target[(d, sc["disease"], off)] = t
    return mult, target


_MULT, _TARGET = _scenario_index()
_PROTECTED = {(d, sc["disease"]) for sc in SCENARIOS for d in sc["districts"]}


# ---- weeks -----------------------------------------------------------------------------------
def week_starts(today):
    """Return (list of Monday dates for N_COMPLETE complete weeks + current week, latest_complete_index)."""
    current = today - datetime.timedelta(days=today.weekday())
    first = current - datetime.timedelta(weeks=N_COMPLETE)
    starts = [first + datetime.timedelta(weeks=i) for i in range(N_COMPLETE + 1)]
    return starts, N_COMPLETE - 1


def seasonal(disease, week_start):
    peak, kappa = DISEASE_MODEL[disease][0], DISEASE_MODEL[disease][1]
    doy = (week_start + datetime.timedelta(days=3)).timetuple().tm_yday
    return math.exp(kappa * (math.cos(2 * math.pi * (doy - peak) / 365.0) - 1.0))


# ---- random helpers --------------------------------------------------------------------------
def _poisson(lam, rng):
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def _noisy(lam, rng):
    if lam <= 0:
        return 0
    if lam < 6:
        return _poisson(lam, rng)
    return max(0, int(round(rng.gauss(lam, 0.65 * math.sqrt(lam)))))


def _binom(n, p, rng):
    if n <= 0 or p <= 0:
        return 0
    if n <= 40:
        return sum(1 for _ in range(n) if rng.random() < p)
    return max(0, min(n, int(round(rng.gauss(n * p, math.sqrt(n * p * (1 - p)))))))


def _split(n, disease, rng):
    _, _, _, p_conf, p_hosp, p_death = DISEASE_MODEL[disease]
    confirmed = _binom(n, p_conf, rng)
    suspected = _binom(n - confirmed, 0.75, rng)
    hosp = _binom(n, p_hosp, rng)
    deaths = _binom(n, p_death, rng)
    return n, confirmed, suspected, hosp, deaths


def _allocate(total, shares):
    """Largest-remainder split of an integer total across facilities."""
    raw = [total * s for s in shares]
    base = [int(x) for x in raw]
    rest = total - sum(base)
    order = sorted(range(len(shares)), key=lambda i: raw[i] - base[i], reverse=True)
    for i in order[:rest]:
        base[i] += 1
    return base


# ---- main generator --------------------------------------------------------------------------
def generate_matrix(today, seed=SEED, missing_rate=0.05):
    """Return ``(starts, latest_idx, matrix)``.

    ``matrix[(facility_code, disease_code, week_idx)] = (cases, confirmed, suspected, hospitalised, deaths)``;
    a missing key means *no report was submitted* (distinct from a genuine zero report).
    """
    rng = random.Random(seed)
    starts, latest = week_starts(today)
    pop = {d["code"]: d["population"] / 1e6 for d in DISTRICTS}
    prov = {d["code"]: d["province"] for d in DISTRICTS}
    facs_by_d = {}
    for f in FACILITIES:
        facs_by_d.setdefault(f["district"], []).append(f)

    matrix = {}
    for w, start in enumerate(starts):
        offset = latest - w  # 0 = latest complete week, -1 = current open week
        for dcode, facs in facs_by_d.items():
            shares = [f["share"] for f in facs]
            for dis_code, *_ in DISEASES:
                peak_rates = DISEASE_MODEL[dis_code][2]
                lam_d = pop[dcode] * peak_rates[prov[dcode]] * DISTRICT_MULT.get((dcode, dis_code), 1.0) * seasonal(dis_code, start)
                key_off = max(offset, 0) if offset >= -1 else offset
                m = _MULT.get((dcode, dis_code, key_off))
                target = _TARGET.get((dcode, dis_code, key_off))
                if m is not None:
                    lam_d *= m
                protected = (dcode, dis_code) in _PROTECTED and -1 <= offset <= 14
                if target is not None:
                    counts = _allocate(target, shares)
                    if target >= 30:
                        counts = [max(0, c + int(round(rng.gauss(0, 0.04 * c)))) for c in counts]
                else:
                    counts = [_noisy(lam_d * s, rng) for s in shares]
                for f, n in zip(facs, counts):
                    if not protected and offset >= 0 and rng.random() < missing_rate:
                        continue  # genuinely missing report
                    matrix[(f["code"], dis_code, w)] = _split(n, dis_code, rng)
    return starts, latest, matrix


def choose_review_exceptions(matrix, latest, seed=SEED):
    """Pick ~8 reports in the last two complete weeks that stay REJECTED / RETURNED (not in outbreak districts).

    Returns ``{(facility, disease, week_idx): 'REJECTED' | 'RETURNED'}``.
    """
    rng = random.Random(seed + 1)
    fac_share = {f["code"]: f for f in FACILITIES}
    candidates = []
    for (fcode, dis, w), vals in matrix.items():
        if w not in (latest, latest - 1):
            continue
        f = fac_share[fcode]
        if (f["district"], dis) in _PROTECTED or f["share"] > 0.31:
            continue
        if dis in ("ILI", "AWD", "TYPHOID", "MALARIA") and vals[0] >= 3:
            candidates.append((fcode, dis, w))
    candidates.sort()
    rng.shuffle(candidates)
    picked = {}
    for i, key in enumerate(candidates[:8]):
        picked[key] = "REJECTED" if i % 2 == 0 else "RETURNED"
    return picked


# ---- engine replica ---------------------------------------------------------------------------
def simulate_alerts(matrix, latest, last_n=14, exclude=(), rules=DEMO_RULES):
    """Replicate the engine (approved rows only) for the most recent ``last_n`` complete weeks.

    Returns a list of dicts: rule, disease, severity, district, province, offset, observed, baseline, pct.
    """
    exclude = set(exclude)
    fac_d = {f["code"]: f["district"] for f in FACILITIES}
    dist = {d["code"]: d for d in DISTRICTS}
    sums = {}
    for (fcode, dis, w), vals in matrix.items():
        if w > latest or (fcode, dis, w) in exclude:
            continue
        k = (fac_d[fcode], dis, w)
        sums[k] = sums.get(k, 0) + vals[0]
    out = []
    for name, dis, method, absolute, pct, mult, min_cases, n, severity in rules:
        for w in range(latest - last_n + 1, latest + 1):
            for dcode in dist:
                cur = sums.get((dcode, dis, w))
                if cur is None or cur < min_cases:
                    continue
                prev = [sums.get((dcode, dis, w - i)) for i in range(1, n + 1)]
                baseline = None
                if all(p is not None for p in prev) and w - n >= 0:
                    baseline = sum(prev) / n
                change = None
                if method == "ABSOLUTE":
                    ok = cur >= absolute
                    if baseline:
                        change = (cur - baseline) / baseline * 100
                else:
                    if baseline is None or baseline <= 0:
                        continue
                    change = (cur - baseline) / baseline * 100
                    ok = change >= pct if method == "PERCENT" else cur >= baseline * mult
                if ok:
                    out.append({"rule": name, "disease": dis, "severity": severity, "district": dcode,
                                "province": dist[dcode]["province"], "offset": latest - w, "observed": cur,
                                "baseline": baseline, "pct": change})
    return out
