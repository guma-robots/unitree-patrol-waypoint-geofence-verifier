# Patrol Waypoint, Geofence & Grade Specification (ZH / EN)

Static verification rules enforced by `unitree-patrol-waypoint-geofence-verifier` (`v1.0.0`).

## 1. Site Boundary & Exclusion Zone Geometry / 厂区外边界与禁行区几何校验

1. Every waypoint `(x, y)` must lie inside or on the edge of `site_boundary` (ray-casting point-in-polygon) and strictly outside every `exclusion_zones` polygon.
2. Each consecutive leg `A -> B` checks its midpoint `(A+B)/2` and edge intersections so straight segments neither clip across concave courtyard voids nor cross inner keep-out boxes.

## 2. Slope & Step Elevation Limits / 坡度角与单步垂直高差限值

1. Leg slope angle is `atan2(|z_b - z_a|, hypot(x_b - x_a, y_b - y_a))` in degrees (vertical step `dxy ~ 0, dz > 0` evaluates to `90 deg`).
2. Default caps: `go2` (`30.0 deg`, `0.16 m`), `b2` (`45.0 deg`, `0.22 m`), `b2w` (`45.0 deg`, `0.20 m`).

## 3. Return-to-Home Battery Budget / 返航电量冗余核算

1. Mission energy combines 3D path distance, platform Wh/100m baseline, and a slope penalty factor `(1 + 0.008 * max_slope_deg_seen)`.
2. End-of-mission reserve `start_battery_pct - estimated_consume_pct` must remain `>= min_reserve_pct` (default `20.0%`); values `< min_reserve_pct + 10%` emit `WARN`.
