"""Zero-dependency 2D/3D patrol waypoint, polygon geofence, slope & RTH battery verifier."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


Point2D = Tuple[float, float]
Point3D = Tuple[float, float, float]

# Published baseline static envelope caps for Unitree quadruped patrol models
PLATFORM_PROFILES: Dict[str, Dict[str, float]] = {
    "go2": {"max_slope_deg": 30.0, "max_step_m": 0.16, "wh_per_100m": 18.0, "battery_wh": 384.0},
    "b2": {"max_slope_deg": 45.0, "max_step_m": 0.22, "wh_per_100m": 42.0, "battery_wh": 2250.0},
    "b2w": {"max_slope_deg": 45.0, "max_step_m": 0.20, "wh_per_100m": 34.0, "battery_wh": 2250.0},
}


@dataclass
class PatrolMissionReport:
    mission_name: str
    platform_profile: str
    waypoint_count: int
    segment_count: int
    total_distance_3d_m: float
    max_slope_deg_seen: float
    max_step_dz_m_seen: float
    geofence_breaches: int
    exclusion_hits: int
    slope_or_step_violations: int
    estimated_consume_pct: float
    remaining_reserve_pct: float
    status: str  # PASS | WARN | REJECT
    warnings: List[str] = field(default_factory=list)
    reject_reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_text(self) -> str:
        lines = [
            f"Unitree Patrol Waypoint & Geofence Verification [{self.status}]",
            f"  Mission / Model  : {self.mission_name} | profile={self.platform_profile} | waypoints={self.waypoint_count} ({self.segment_count} legs)",
            f"  3D Path & Grade  : dist={self.total_distance_3d_m:.2f} m | max_slope={self.max_slope_deg_seen:.2f} deg | max_dz={self.max_step_dz_m_seen:.3f} m",
            f"  Safety Counters  : site_breaches={self.geofence_breaches}, exclusion_hits={self.exclusion_hits}, grade_violations={self.slope_or_step_violations}",
            f"  Battery Margin   : estimated_use={self.estimated_consume_pct:.2f}% | end_reserve={self.remaining_reserve_pct:.2f}%",
        ]
        for w in self.warnings:
            lines.append(f"  [WARN]   {w}")
        for r in self.reject_reasons:
            lines.append(f"  [REJECT] {r}")
        return "\n".join(lines)


def _finite_float(val: Any, context: str) -> float:
    try:
        f = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context}: expected finite number, got '{val}'.") from exc
    if not math.isfinite(f):
        raise ValueError(f"{context}: non-finite NaN/Inf value (fail-closed).")
    return f


def _parse_polygon_2d(raw_poly: Any, context: str) -> List[Point2D]:
    if not isinstance(raw_poly, list) or len(raw_poly) < 3:
        raise ValueError(f"{context}: polygon must have at least 3 [x, y] vertices.")
    pts: List[Point2D] = []
    for i, item in enumerate(raw_poly):
        if isinstance(item, dict):
            x = _finite_float(item.get("x"), f"{context}[{i}].x")
            y = _finite_float(item.get("y"), f"{context}[{i}].y")
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            x = _finite_float(item[0], f"{context}[{i}][0]")
            y = _finite_float(item[1], f"{context}[{i}][1]")
        else:
            raise ValueError(f"{context}[{i}]: expected [x, y] or {{'x','y'}} vertex.")
        pts.append((x, y))
    return pts


def _parse_waypoints_3d(raw_wps: Any) -> List[Point3D]:
    if not isinstance(raw_wps, list) or len(raw_wps) < 2:
        raise ValueError("waypoints must be a list with at least 2 points.")
    wps: List[Point3D] = []
    for i, item in enumerate(raw_wps):
        if isinstance(item, dict):
            x = _finite_float(item.get("x"), f"waypoints[{i}].x")
            y = _finite_float(item.get("y"), f"waypoints[{i}].y")
            z = _finite_float(item.get("z", 0.0), f"waypoints[{i}].z")
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            x = _finite_float(item[0], f"waypoints[{i}][0]")
            y = _finite_float(item[1], f"waypoints[{i}][1]")
            z = _finite_float(item[2], f"waypoints[{i}][2]") if len(item) >= 3 else 0.0
        else:
            raise ValueError(f"waypoints[{i}]: expected [x, y, z] or {{'x','y','z'}}.")
        wps.append((x, y, z))
    return wps


def _point_on_segment(p: Point2D, a: Point2D, b: Point2D, eps: float = 1e-9) -> bool:
    cross = (p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])
    if abs(cross) > eps:
        return False
    return (
        min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps
        and min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps
    )


def _point_in_polygon(pt: Point2D, poly: Sequence[Point2D]) -> bool:
    n = len(poly)
    for i in range(n):
        if _point_on_segment(pt, poly[i], poly[(i + 1) % n]):
            return True
    inside = False
    x, y = pt
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1):
            inside = not inside
    return inside


def _orient(a: Point2D, b: Point2D, c: Point2D) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _segments_intersect(a1: Point2D, a2: Point2D, b1: Point2D, b2: Point2D, eps: float = 1e-9) -> bool:
    o1 = _orient(a1, a2, b1)
    o2 = _orient(a1, a2, b2)
    o3 = _orient(b1, b2, a1)
    o4 = _orient(b1, b2, a2)
    if (o1 > eps and o2 < -eps or o1 < -eps and o2 > eps) and (
        o3 > eps and o4 < -eps or o3 < -eps and o4 > eps
    ):
        return True
    if abs(o1) <= eps and _point_on_segment(b1, a1, a2, eps):
        return True
    if abs(o2) <= eps and _point_on_segment(b2, a1, a2, eps):
        return True
    if abs(o3) <= eps and _point_on_segment(a1, b1, b2, eps):
        return True
    if abs(o4) <= eps and _point_on_segment(a2, b1, b2, eps):
        return True
    return False


def _segment_crosses_polygon_edges(a: Point2D, b: Point2D, poly: Sequence[Point2D]) -> bool:
    n = len(poly)
    for i in range(n):
        if _segments_intersect(a, b, poly[i], poly[(i + 1) % n]):
            return True
    return False


def verify_mission_dict(
    data: Dict[str, Any],
    *,
    profile: Optional[str] = None,
    max_slope_deg: Optional[float] = None,
    max_step_m: Optional[float] = None,
    min_reserve_pct: float = 20.0,
) -> PatrolMissionReport:
    if not isinstance(data, dict):
        raise ValueError("Mission root JSON must be an object.")

    mission_name = str(data.get("mission_name") or "unitree_patrol").strip()
    chosen_profile = (profile or str(data.get("platform_profile") or "b2")).strip().lower()
    if chosen_profile not in PLATFORM_PROFILES:
        raise ValueError(f"Unsupported platform_profile '{chosen_profile}'. Expected one of {sorted(PLATFORM_PROFILES)}.")

    spec = PLATFORM_PROFILES[chosen_profile]
    slope_cap = _finite_float(max_slope_deg if max_slope_deg is not None else spec["max_slope_deg"], "max_slope_deg")
    step_cap = _finite_float(max_step_m if max_step_m is not None else spec["max_step_m"], "max_step_m")
    reserve_floor = _finite_float(min_reserve_pct, "min_reserve_pct")
    if slope_cap <= 0.0 or step_cap <= 0.0 or not (0.0 <= reserve_floor <= 90.0):
        raise ValueError("Invalid slope/step or reserve_floor bounds.")

    start_soc = _finite_float(data.get("start_battery_pct", 100.0), "start_battery_pct")
    if not (0.0 < start_soc <= 100.0):
        raise ValueError(f"start_battery_pct must be in (0, 100], got {start_soc}.")

    wps = _parse_waypoints_3d(data.get("waypoints"))
    site_poly = _parse_polygon_2d(data.get("site_boundary"), "site_boundary") if data.get("site_boundary") is not None else None
    raw_excl = data.get("exclusion_zones") or []
    if not isinstance(raw_excl, list):
        raise ValueError("exclusion_zones must be a list of polygon zones.")

    exclusions: List[Tuple[str, List[Point2D]]] = []
    for idx, z in enumerate(raw_excl):
        if isinstance(z, dict):
            zname = str(z.get("name") or f"zone_{idx + 1}")
            poly = _parse_polygon_2d(z.get("polygon"), f"exclusion_zones[{idx}].polygon")
        else:
            zname = f"zone_{idx + 1}"
            poly = _parse_polygon_2d(z, f"exclusion_zones[{idx}]")
        exclusions.append((zname, poly))

    warnings: List[str] = []
    rejects: List[str] = []
    geofence_breaches = 0
    exclusion_hits = 0
    grade_violations = 0

    for i, wp in enumerate(wps):
        p2 = (wp[0], wp[1])
        if site_poly is not None and not _point_in_polygon(p2, site_poly):
            geofence_breaches += 1
            rejects.append(f"Waypoint {i} {p2} is outside site_boundary.")
        for zname, poly in exclusions:
            if _point_in_polygon(p2, poly):
                exclusion_hits += 1
                rejects.append(f"Waypoint {i} {p2} falls inside exclusion zone '{zname}'.")

    total_dist_3d = 0.0
    max_slope_seen = 0.0
    max_dz_seen = 0.0

    for i in range(len(wps) - 1):
        a = wps[i]
        b = wps[i + 1]
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        dz = abs(b[2] - a[2])
        dxy = math.hypot(dx, dy)
        d3 = math.hypot(dxy, dz)
        total_dist_3d += d3
        max_dz_seen = max(max_dz_seen, dz)

        if d3 < 1e-6:
            warnings.append(f"Leg {i}->{i + 1} has near-zero length ({d3:.4f} m); duplicate waypoint.")
            continue

        if dxy < 1e-6 and dz > 0.0:
            slope_deg = 90.0
        else:
            slope_deg = math.degrees(math.atan2(dz, dxy))
        max_slope_seen = max(max_slope_seen, slope_deg)

        if slope_deg > slope_cap:
            grade_violations += 1
            rejects.append(f"Leg {i}->{i + 1} slope {slope_deg:.2f} deg exceeds {chosen_profile} cap {slope_cap:.1f} deg.")
        if dz > step_cap:
            grade_violations += 1
            rejects.append(f"Leg {i}->{i + 1} elevation delta {dz:.3f} m exceeds {chosen_profile} step cap {step_cap:.3f} m.")

        a2, b2 = (a[0], a[1]), (b[0], b[1])
        mid2 = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)
        if site_poly is not None:
            if not _point_in_polygon(mid2, site_poly):
                geofence_breaches += 1
                rejects.append(f"Leg {i}->{i + 1} midpoint {mid2} exits site_boundary.")
            elif _segment_crosses_polygon_edges(a2, b2, site_poly):
                # Only count edge crossing as breach if endpoints weren't merely grazing a corner while interior stayed inside
                q1 = (a[0] + 0.25 * dx, a[1] + 0.25 * dy)
                q3 = (a[0] + 0.75 * dx, a[1] + 0.75 * dy)
                if not (_point_in_polygon(q1, site_poly) and _point_in_polygon(q3, site_poly)):
                    geofence_breaches += 1
                    rejects.append(f"Leg {i}->{i + 1} crosses outside concave site_boundary.")

        for zname, poly in exclusions:
            if _segment_crosses_polygon_edges(a2, b2, poly) or _point_in_polygon(mid2, poly):
                exclusion_hits += 1
                rejects.append(f"Leg {i}->{i + 1} intersects exclusion zone '{zname}'.")

    # Estimate mission energy with terrain/slope penalty (1 + 0.015 * avg/max penalty proxy)
    energy_wh = (total_dist_3d / 100.0) * spec["wh_per_100m"] * (1.0 + 0.008 * max_slope_seen)
    consume_pct = 100.0 * energy_wh / spec["battery_wh"]
    remaining_pct = start_soc - consume_pct

    if remaining_pct < reserve_floor:
        rejects.append(
            f"Projected end-of-mission battery reserve {remaining_pct:.2f}% < {reserve_floor:.1f}% RTH floor (consume={consume_pct:.2f}%)."
        )
    elif remaining_pct < reserve_floor + 10.0:
        warnings.append(f"Tight battery margin: remaining {remaining_pct:.2f}% is within 10% of RTH floor.")

    status = "REJECT" if rejects else ("WARN" if warnings else "PASS")
    return PatrolMissionReport(
        mission_name=mission_name,
        platform_profile=chosen_profile,
        waypoint_count=len(wps),
        segment_count=len(wps) - 1,
        total_distance_3d_m=round(total_dist_3d, 3),
        max_slope_deg_seen=round(max_slope_seen, 3),
        max_step_dz_m_seen=round(max_dz_seen, 3),
        geofence_breaches=geofence_breaches,
        exclusion_hits=exclusion_hits,
        slope_or_step_violations=grade_violations,
        estimated_consume_pct=round(consume_pct, 3),
        remaining_reserve_pct=round(remaining_pct, 3),
        status=status,
        warnings=warnings,
        reject_reasons=rejects,
    )


def verify_mission_json_text(text: str, **kwargs: Any) -> PatrolMissionReport:
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed mission JSON: {exc}") from exc
    return verify_mission_dict(obj, **kwargs)


def verify_mission_file(path: str | Path, **kwargs: Any) -> PatrolMissionReport:
    return verify_mission_json_text(Path(path).read_text(encoding="utf-8"), **kwargs)


def build_demo_mission_json() -> str:
    """Return a clean Unitree B2 substation patrol mission within site boundary & exclusion zone."""
    demo = {
        "mission_name": "substation_bay_b2_patrol_demo",
        "platform_profile": "b2",
        "start_battery_pct": 92.0,
        "site_boundary": [[0.0, 0.0], [80.0, 0.0], [80.0, 60.0], [0.0, 60.0]],
        "exclusion_zones": [
            {"name": "hv_transformer_pit", "polygon": [[30.0, 20.0], [45.0, 20.0], [45.0, 35.0], [30.0, 35.0]]}
        ],
        "waypoints": [
            {"x": 5.0, "y": 5.0, "z": 0.0},
            {"x": 20.0, "y": 5.0, "z": 0.12},
            {"x": 20.0, "y": 45.0, "z": 0.25},
            {"x": 60.0, "y": 45.0, "z": 0.25},
            {"x": 60.0, "y": 10.0, "z": 0.10},
            {"x": 5.0, "y": 5.0, "z": 0.0},
        ],
    }
    return json.dumps(demo, indent=2) + "\n"
