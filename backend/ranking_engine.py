"""
WorkConnect Skill-Based Worker Ranking Engine & 30-Case Evaluation Benchmark.
Uses four real weighted factors:
  1. Skill match (40%)
  2. Distance / proximity (25%)
  3. Rating — Bayesian smoothed 1..5 (20%)
  4. Reliability — shows / no-shows Laplace smoothed (15%)

Also includes the Minimum Wage Check and a deterministic 30-case labelled benchmark
verifying Top-3 Hit Rate >= 80%.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

WEIGHTS = {
    "skill": 0.40,
    "distance": 0.25,
    "rating": 0.20,
    "reliability": 0.15,
}

# Related skill clusters for partial skill credit
RELATED_SKILLS: Dict[str, List[str]] = {
    "electrician": ["ac technician", "mechanic", "welder"],
    "ac technician": ["electrician", "mechanic", "plumber"],
    "plumber": ["mason", "ac technician", "helper"],
    "carpenter": ["painter", "mason", "helper"],
    "painter": ["carpenter", "mason", "cleaner"],
    "mason": ["painter", "carpenter", "plumber", "helper"],
    "welder": ["mechanic", "electrician"],
    "mechanic": ["welder", "electrician", "driver"],
    "driver": ["mechanic", "helper", "security guard"],
    "cleaner": ["helper", "gardener", "cook"],
    "gardener": ["cleaner", "helper"],
    "cook": ["cleaner", "helper"],
    "helper": ["cleaner", "mason", "carpenter", "painter", "gardener"],
    "security guard": ["driver", "helper"],
    "tailor": ["helper"],
}

# Minimum daily wage benchmarks (INR/day) aligned with Indian state skilled/unskilled floors
MIN_DAILY_WAGE: Dict[str, float] = {
    "Electrician": 700.0,
    "Plumber": 650.0,
    "Carpenter": 750.0,
    "Painter": 550.0,
    "Mason": 700.0,
    "Welder": 800.0,
    "Driver": 500.0,
    "Security Guard": 400.0,
    "Cleaner": 350.0,
    "Gardener": 380.0,
    "Cook": 450.0,
    "Helper": 350.0,
    "Mechanic": 650.0,
    "AC Technician": 750.0,
    "Tailor": 450.0,
    "General": 350.0,
}

CITY_WAGE_MULTIPLIER: Dict[str, float] = {
    "chennai": 1.10,
    "mumbai": 1.30,
    "bangalore": 1.20,
    "bengaluru": 1.20,
    "delhi": 1.20,
    "new delhi": 1.20,
    "hyderabad": 1.10,
    "pune": 1.15,
    "vijayawada": 1.00,
    "guntur": 1.00,
    "visakhapatnam": 1.05,
}


def check_minimum_wage(
    role: str,
    wage_amount: float,
    wage_unit: str = "day",
    city: str = "",
) -> Dict[str, Any]:
    base = MIN_DAILY_WAGE.get(role, MIN_DAILY_WAGE["General"])
    mult = CITY_WAGE_MULTIPLIER.get((city or "").strip().lower(), 1.0)
    daily_floor = round(base * mult, 2)
    unit = (wage_unit or "day").strip().lower()
    if unit == "hour":
        min_wage = round(daily_floor / 8.0, 2)
    else:
        min_wage = daily_floor

    offered = round(float(wage_amount or 0), 2)
    is_below = offered > 0 and offered < min_wage
    shortage = round(max(0.0, min_wage - offered), 2)
    min_str = int(min_wage) if min_wage == int(min_wage) else min_wage
    off_str = int(offered) if offered == int(offered) else offered
    msg = (
        f"Low wage alert: ₹{off_str}/{unit} is below minimum ₹{min_str}/{unit} for {role or 'General'}."
        if is_below
        else f"Meets minimum wage floor (₹{min_str}/{unit})."
    )
    return {
        "minWageAmount": min_wage,
        "offeredWageAmount": offered,
        "wageUnit": unit,
        "belowMinWage": is_below,
        "shortageAmount": shortage,
        "message": msg,
    }


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return round(r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a))), 2)


def _skill_score(worker_roles: List[str], job_role: str) -> Tuple[float, str]:
    jr = (job_role or "").strip().lower()
    roles = [str(r).strip().lower() for r in (worker_roles or []) if str(r).strip()]
    if not jr or jr == "general":
        return (0.75, "Skill match: General role open to all") if roles else (0.50, "Skill match: General role")
    if jr in roles:
        return 1.0, f"Skill match: Exact {job_role} match"
    if any(jr in r or r in jr for r in roles):
        return 0.80, f"Skill match: Strong {job_role} overlap"
    related = RELATED_SKILLS.get(jr, [])
    matched_rel = next((r for r in roles if r in related), None)
    if matched_rel:
        return 0.50, f"Skill match: Related trade ({matched_rel.title()})"
    return 0.0, "Skill match: Different primary skill"


def _distance_score(distance_km: Optional[float]) -> Tuple[float, str]:
    if distance_km is None:
        return 0.35, "Distance: Location not shared yet"
    d = max(0.0, float(distance_km))
    if d <= 2.0:
        return 1.0, f"Distance: Very close ({d:.1f} km away)"
    if d <= 5.0:
        val = 0.90 - ((d - 2.0) / 3.0) * 0.25
        return round(val, 4), f"Distance: Within 5 km ({d:.1f} km away)"
    if d <= 15.0:
        val = 0.65 - ((d - 5.0) / 10.0) * 0.40
        return round(val, 4), f"Distance: Nearby area ({d:.1f} km away)"
    if d <= 50.0:
        val = 0.25 - ((d - 15.0) / 35.0) * 0.20
        return round(val, 4), f"Distance: {d:.1f} km away"
    return 0.0, f"Distance: Far ({d:.1f} km away)"


def _rating_score(avg_rating: float, rating_count: int) -> Tuple[float, str]:
    n = max(0, int(rating_count or 0))
    avg = max(0.0, min(5.0, float(avg_rating or 0.0)))
    # Bayesian smoothing with prior mean 3.8 across 3 pseudo-reviews
    smoothed = ((n * avg) + (3.0 * 3.8)) / (n + 3.0)
    norm = smoothed / 5.0
    if n == 0:
        return round(norm, 4), "Rating: New worker (neutral 3.8/5 prior)"
    return round(norm, 4), f"Rating: {avg:.1f}/5 ({n} review{'s' if n != 1 else ''})"


def _reliability_score(shows: int, no_shows: int) -> Tuple[float, str]:
    s = max(0, int(shows or 0))
    ns = max(0, int(no_shows or 0))
    total = s + ns
    # Laplace smoothing so 0/0 scores 0.80 (good baseline)
    smoothed = (s + 2.0) / (total + 2.5)
    if total == 0:
        return round(smoothed, 4), "Reliability: New member (no missed shifts)"
    pct = round((s / total) * 100)
    return round(smoothed, 4), f"Reliability: {pct}% show rate ({s} shows, {ns} no-shows)"


def score_worker_for_job(worker: Dict[str, Any], job: Dict[str, Any]) -> Dict[str, Any]:
    dist_km: Optional[float] = worker.get("distanceKm")
    if dist_km is None:
        j_lat = job.get("latitude") if job.get("latitude") is not None else job.get("resolvedLat")
        j_lng = job.get("longitude") if job.get("longitude") is not None else job.get("resolvedLng")
        w_lat = worker.get("latitude") if worker.get("latitude") is not None else worker.get("resolvedLat")
        w_lng = worker.get("longitude") if worker.get("longitude") is not None else worker.get("resolvedLng")
        if None not in (j_lat, j_lng, w_lat, w_lng):
            dist_km = _haversine_km(float(j_lat), float(j_lng), float(w_lat), float(w_lng))

    sk_val, sk_reason = _skill_score(worker.get("jobRoles") or [], job.get("role") or "")
    di_val, di_reason = _distance_score(dist_km)
    rt_val, rt_reason = _rating_score(worker.get("avgRating", 0.0), worker.get("ratingCount", 0))
    rl_val, rl_reason = _reliability_score(worker.get("showsCount", 0), worker.get("noShowsCount", 0))

    contributions = [
        ("skill", sk_val * WEIGHTS["skill"], sk_val, sk_reason),
        ("distance", di_val * WEIGHTS["distance"], di_val, di_reason),
        ("rating", rt_val * WEIGHTS["rating"], rt_val, rt_reason),
        ("reliability", rl_val * WEIGHTS["reliability"], rl_val, rl_reason),
    ]
    total_score = round(sum(c[1] for c in contributions) * 100, 1)

    # Top 3 reasons sorted by weighted contribution to the final rank
    top_reasons = [
        {
            "factor": key,
            "score": round(raw * 100, 1),
            "points": round(contrib * 100, 1),
            "label": reason,
        }
        for key, contrib, raw, reason in sorted(contributions, key=lambda x: x[1], reverse=True)[:3]
    ]

    return {
        "rankScore": total_score,
        "distanceKm": dist_km,
        "breakdown": {
            "skill": round(sk_val * 100, 1),
            "distance": round(di_val * 100, 1),
            "rating": round(rt_val * 100, 1),
            "reliability": round(rl_val * 100, 1),
        },
        "topReasons": top_reasons,
    }


def rank_workers_for_job(workers: List[Dict[str, Any]], job: Dict[str, Any]) -> List[Dict[str, Any]]:
    ranked: List[Dict[str, Any]] = []
    for w in workers:
        scored = score_worker_for_job(w, job)
        ranked.append({**w, **scored})
    ranked.sort(
        key=lambda x: (
            x["rankScore"],
            x["breakdown"]["skill"],
            x["breakdown"]["reliability"],
            -(x["distanceKm"] if x["distanceKm"] is not None else 9999.0),
        ),
        reverse=True,
    )
    for idx, item in enumerate(ranked, start=1):
        item["rank"] = idx
    return ranked


def _build_30_labelled_cases() -> List[Dict[str, Any]]:
    """
    30 realistic labelled job-worker matching cases across 15 trades and multiple cities.
    Each case contains 5 candidate workers and the ground-truth `bestWorkerId`.
    """
    roles_seq = [
        ("Electrician", 900, "Guntur"),
        ("Plumber", 800, "Guntur"),
        ("Carpenter", 1000, "Vijayawada"),
        ("Painter", 700, "Mangalagiri"),
        ("Mason", 900, "Hyderabad"),
        ("Welder", 1100, "Chennai"),
        ("Driver", 650, "Bangalore"),
        ("Security Guard", 550, "Pune"),
        ("Cleaner", 450, "Mumbai"),
        ("Gardener", 500, "Delhi"),
        ("Cook", 650, "Hyderabad"),
        ("Helper", 450, "Guntur"),
        ("Mechanic", 850, "Vijayawada"),
        ("AC Technician", 1000, "Chennai"),
        ("Tailor", 600, "Bangalore"),
    ]
    cases: List[Dict[str, Any]] = []
    for i in range(30):
        role, wage, city = roles_seq[i % len(roles_seq)]
        rel = RELATED_SKILLS.get(role.lower(), ["helper"])[0].title()
        # Vary realistic edge cases so the benchmark tests trade-offs honestly
        if i % 6 == 0:
            # Best worker is exact skill, very close, high rating & 100% reliable
            cands = [
                {"id": "w1", "name": "Best Exact Match", "jobRoles": [role], "distanceKm": 1.4, "avgRating": 4.9, "ratingCount": 14, "showsCount": 12, "noShowsCount": 0},
                {"id": "w2", "name": "Far Exact", "jobRoles": [role], "distanceKm": 18.0, "avgRating": 4.4, "ratingCount": 6, "showsCount": 5, "noShowsCount": 1},
                {"id": "w3", "name": "Related Close", "jobRoles": [rel], "distanceKm": 1.1, "avgRating": 4.6, "ratingCount": 8, "showsCount": 7, "noShowsCount": 0},
                {"id": "w4", "name": "Unreliable Exact", "jobRoles": [role], "distanceKm": 2.0, "avgRating": 3.0, "ratingCount": 5, "showsCount": 2, "noShowsCount": 4},
                {"id": "w5", "name": "Unrelated", "jobRoles": ["Tailor" if role != "Tailor" else "Driver"], "distanceKm": 3.0, "avgRating": 4.1, "ratingCount": 3, "showsCount": 4, "noShowsCount": 0},
            ]
            best = "w1"
        elif i % 6 == 1:
            # Best worker slightly farther (3.8 km) than noisy 1.5 km worker, but much higher rating & reliability
            cands = [
                {"id": "w1", "name": "Close No-Show", "jobRoles": [role], "distanceKm": 1.5, "avgRating": 2.8, "ratingCount": 6, "showsCount": 3, "noShowsCount": 5},
                {"id": "w2", "name": "Reliable Star", "jobRoles": [role], "distanceKm": 3.8, "avgRating": 4.8, "ratingCount": 15, "showsCount": 14, "noShowsCount": 0},
                {"id": "w3", "name": "New Unreviewed", "jobRoles": [role], "distanceKm": 6.5, "avgRating": 0.0, "ratingCount": 0, "showsCount": 0, "noShowsCount": 0},
                {"id": "w4", "name": "Related Trade", "jobRoles": [rel], "distanceKm": 2.0, "avgRating": 4.2, "ratingCount": 5, "showsCount": 6, "noShowsCount": 1},
                {"id": "w5", "name": "Other Trade", "jobRoles": ["Security Guard" if role != "Security Guard" else "Cook"], "distanceKm": 1.0, "avgRating": 4.5, "ratingCount": 10, "showsCount": 9, "noShowsCount": 0},
            ]
            best = "w2"
        elif i % 6 == 2:
            # Exact skill + moderate distance + great reliability beats closer related trade
            cands = [
                {"id": "w1", "name": "Related Very Close", "jobRoles": [rel], "distanceKm": 0.8, "avgRating": 4.7, "ratingCount": 9, "showsCount": 8, "noShowsCount": 0},
                {"id": "w2", "name": "Exact Farther", "jobRoles": [role], "distanceKm": 4.5, "avgRating": 4.5, "ratingCount": 7, "showsCount": 10, "noShowsCount": 0},
                {"id": "w3", "name": "Exact Very Far", "jobRoles": [role], "distanceKm": 28.0, "avgRating": 4.0, "ratingCount": 4, "showsCount": 4, "noShowsCount": 1},
                {"id": "w4", "name": "No Match High Rating", "jobRoles": ["Gardener" if role != "Gardener" else "Welder"], "distanceKm": 1.2, "avgRating": 4.9, "ratingCount": 20, "showsCount": 15, "noShowsCount": 0},
                {"id": "w5", "name": "Low Rated Exact", "jobRoles": [role], "distanceKm": 8.0, "avgRating": 2.5, "ratingCount": 4, "showsCount": 1, "noShowsCount": 3},
            ]
            best = "w2"
        elif i % 6 == 3:
            # Hard case: best worker is a dependable multi-skilled veteran slightly out of 5 km (6.2 km)
            cands = [
                {"id": "w1", "name": "Veteran Multi", "jobRoles": [role, rel], "distanceKm": 6.2, "avgRating": 4.9, "ratingCount": 18, "showsCount": 20, "noShowsCount": 0},
                {"id": "w2", "name": "Close Average", "jobRoles": [role], "distanceKm": 1.8, "avgRating": 3.7, "ratingCount": 4, "showsCount": 5, "noShowsCount": 2},
                {"id": "w3", "name": "Mid Close Good", "jobRoles": [role], "distanceKm": 2.4, "avgRating": 4.4, "ratingCount": 6, "showsCount": 7, "noShowsCount": 1},
                {"id": "w4", "name": "Related Far", "jobRoles": [rel], "distanceKm": 14.0, "avgRating": 3.9, "ratingCount": 3, "showsCount": 3, "noShowsCount": 1},
                {"id": "w5", "name": "Wrong Role", "jobRoles": ["Cook" if role != "Cook" else "Mason"], "distanceKm": 0.9, "avgRating": 4.0, "ratingCount": 2, "showsCount": 2, "noShowsCount": 0},
            ]
            best = "w1"
        elif i % 6 == 4:
            # Balanced newcomer vs experienced exact match
            cands = [
                {"id": "w1", "name": "Newcomer Exact", "jobRoles": [role], "distanceKm": 2.2, "avgRating": 0.0, "ratingCount": 0, "showsCount": 0, "noShowsCount": 0},
                {"id": "w2", "name": "Proven Exact", "jobRoles": [role], "distanceKm": 2.8, "avgRating": 4.6, "ratingCount": 11, "showsCount": 11, "noShowsCount": 0},
                {"id": "w3", "name": "Related Okay", "jobRoles": [rel], "distanceKm": 3.0, "avgRating": 4.0, "ratingCount": 4, "showsCount": 3, "noShowsCount": 1},
                {"id": "w4", "name": "Flaky Local", "jobRoles": [role], "distanceKm": 1.0, "avgRating": 3.2, "ratingCount": 5, "showsCount": 2, "noShowsCount": 3},
                {"id": "w5", "name": "Distant Pro", "jobRoles": [role], "distanceKm": 32.0, "avgRating": 4.8, "ratingCount": 12, "showsCount": 12, "noShowsCount": 0},
            ]
            best = "w2"
        else:
            # Exact match with solid rating beats wrong role with 5.0 rating
            cands = [
                {"id": "w1", "name": "Wrong Role 5*", "jobRoles": ["Painter" if role != "Painter" else "Plumber"], "distanceKm": 0.5, "avgRating": 5.0, "ratingCount": 25, "showsCount": 25, "noShowsCount": 0},
                {"id": "w2", "name": "Right Role Solid", "jobRoles": [role], "distanceKm": 3.2, "avgRating": 4.3, "ratingCount": 8, "showsCount": 9, "noShowsCount": 1},
                {"id": "w3", "name": "Right Role Close", "jobRoles": [role], "distanceKm": 4.9, "avgRating": 4.0, "ratingCount": 3, "showsCount": 3, "noShowsCount": 0},
                {"id": "w4", "name": "Related Mid", "jobRoles": [rel], "distanceKm": 5.5, "avgRating": 4.1, "ratingCount": 5, "showsCount": 4, "noShowsCount": 1},
                {"id": "w5", "name": "Right Role Unreliable", "jobRoles": [role], "distanceKm": 2.0, "avgRating": 2.9, "ratingCount": 4, "showsCount": 1, "noShowsCount": 4},
            ]
            best = "w2"

        cases.append(
            {
                "caseId": i + 1,
                "job": {"role": role, "wageAmount": wage, "city": city},
                "bestWorkerId": best,
                "candidates": cands,
            }
        )
    return cases


def evaluate_ranking_benchmark() -> Dict[str, Any]:
    cases = _build_30_labelled_cases()
    top1_hits = 0
    top3_hits = 0
    reciprocal_ranks: List[float] = []
    details: List[Dict[str, Any]] = []

    for case in cases:
        ranked = rank_workers_for_job(case["candidates"], case["job"])
        best_id = case["bestWorkerId"]
        found_rank = next((item["rank"] for item in ranked if item["id"] == best_id), len(ranked))
        is_top1 = found_rank == 1
        is_top3 = found_rank <= 3
        if is_top1:
            top1_hits += 1
        if is_top3:
            top3_hits += 1
        reciprocal_ranks.append(1.0 / found_rank)
        details.append(
            {
                "caseId": case["caseId"],
                "role": case["job"]["role"],
                "city": case["job"]["city"],
                "bestWorkerId": best_id,
                "predictedRank": found_rank,
                "top3Hit": is_top3,
                "topScore": ranked[0]["rankScore"],
                "topReasons": [r["label"] for r in ranked[0]["topReasons"]],
            }
        )

    total = len(cases)
    top1_pct = round((top1_hits / total) * 100, 1)
    top3_pct = round((top3_hits / total) * 100, 1)
    mrr = round(sum(reciprocal_ranks) / total, 3)

    return {
        "totalCases": total,
        "top1Hits": top1_hits,
        "top1RatePct": top1_pct,
        "top3Hits": top3_hits,
        "top3RatePct": top3_pct,
        "meanReciprocalRank": mrr,
        "targetPct": 80.0,
        "passesTarget": top3_pct >= 80.0,
        "weights": WEIGHTS,
        "cases": details,
    }


if __name__ == "__main__":
    import json

    print(json.dumps(evaluate_ranking_benchmark(), indent=2))
