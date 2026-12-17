import json
from pathlib import Path
import tempfile
import unittest

from unitree_geofence_verifier import (
    build_demo_mission_json,
    cli_main,
    verify_mission_dict,
    verify_mission_json_text,
)


def _base_mission(**overrides) -> dict:
    m = {
        "mission_name": "unit_test_patrol",
        "platform_profile": "b2",
        "start_battery_pct": 95.0,
        "site_boundary": [[0, 0], [50, 0], [50, 50], [0, 50]],
        "exclusion_zones": [{"name": "pit", "polygon": [[20, 20], [30, 20], [30, 30], [20, 30]]}],
        "waypoints": [[5, 5, 0], [40, 5, 0], [40, 40, 0], [5, 40, 0]],
    }
    m.update(overrides)
    return m


class TestGeofenceVerifier(unittest.TestCase):
    def test_01_demo_mission_passes(self) -> None:
        report = verify_mission_json_text(build_demo_mission_json())
        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.geofence_breaches, 0)
        self.assertEqual(report.exclusion_hits, 0)
        self.assertEqual(report.slope_or_step_violations, 0)

    def test_02_waypoint_outside_site_boundary_rejected(self) -> None:
        m = _base_mission(waypoints=[[5, 5, 0], [60, 10, 0]])
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "REJECT")
        self.assertGreaterEqual(report.geofence_breaches, 1)

    def test_03_waypoint_inside_exclusion_zone_rejected(self) -> None:
        m = _base_mission(waypoints=[[5, 5, 0], [25, 25, 0]])
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "REJECT")
        self.assertGreaterEqual(report.exclusion_hits, 1)

    def test_04_leg_crossing_exclusion_zone_rejected(self) -> None:
        # Both endpoints outside pit (20..30, 20..30), straight line crosses straight through it!
        m = _base_mission(waypoints=[[10, 25, 0], [40, 25, 0]])
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "REJECT")
        self.assertGreaterEqual(report.exclusion_hits, 1)

    def test_05_concave_site_u_bend_leg_exit_rejected(self) -> None:
        # U-shaped courtyard: leg connecting left wing (5,35) to right wing (35,35) crosses outside courtyard!
        u_poly = [[0, 0], [40, 0], [40, 40], [28, 40], [28, 15], [12, 15], [12, 40], [0, 40]]
        m = _base_mission(site_boundary=u_poly, exclusion_zones=[], waypoints=[[5, 35, 0], [35, 35, 0]])
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "REJECT")
        self.assertGreaterEqual(report.geofence_breaches, 1)

    def test_06_go2_slope_violation_rejected(self) -> None:
        # 1m horizontal, 0.9m vertical -> 41.99 deg (> Go2 30 deg cap)
        m = _base_mission(
            platform_profile="go2",
            exclusion_zones=[],
            waypoints=[[5, 5, 0.0], [6, 5, 0.14], [7, 5, 1.04]],
        )
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "REJECT")
        self.assertGreaterEqual(report.slope_or_step_violations, 1)

    def test_07_step_elevation_jump_rejected(self) -> None:
        # Horizontal 10m -> gentle slope (~2.3 deg) but single-leg dz = 0.40m > B2 0.22m cap
        m = _base_mission(exclusion_zones=[], waypoints=[[5, 5, 0.0], [15, 5, 0.40]])
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "REJECT")
        self.assertGreaterEqual(report.slope_or_step_violations, 1)

    def test_08_low_rth_battery_reserve_rejected(self) -> None:
        # Start at 22% SoC and travel 200m on Go2 (~9.4% consume) -> ends around 12.6% < 20% RTH floor
        m = _base_mission(
            platform_profile="go2",
            start_battery_pct=22.0,
            site_boundary=[[0, 0], [300, 0], [300, 300], [0, 300]],
            exclusion_zones=[],
            waypoints=[[10, 10, 0], [210, 10, 0]],
        )
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "REJECT")
        self.assertTrue(any("battery reserve" in r.lower() for r in report.reject_reasons))

    def test_09_tight_battery_margin_warns(self) -> None:
        # Start at 27% SoC on B2 short leg (~0.4% use) -> remaining ~26.6% within [20%, 30%) -> WARN
        m = _base_mission(start_battery_pct=27.0, exclusion_zones=[], waypoints=[[5, 5, 0], [25, 5, 0]])
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "WARN")
        self.assertTrue(any("tight battery margin" in w.lower() for w in report.warnings))

    def test_10_nan_or_bad_polygon_fails_closed(self) -> None:
        m_nan = _base_mission(waypoints=[[5, 5, 0], ["nan", 10, 0]])
        with self.assertRaises(ValueError):
            verify_mission_dict(m_nan)

        m_poly = _base_mission(site_boundary=[[0, 0], [10, 0]])
        with self.assertRaises(ValueError):
            verify_mission_dict(m_poly)

    def test_11_duplicate_waypoint_triggers_warn(self) -> None:
        m = _base_mission(exclusion_zones=[], waypoints=[[5, 5, 0], [5, 5, 0], [15, 5, 0]])
        report = verify_mission_dict(m)
        self.assertEqual(report.status, "WARN")
        self.assertTrue(any("duplicate waypoint" in w.lower() for w in report.warnings))

    def test_12_cli_demo_verify_strict_and_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "warn_mission.json"
            out_json = Path(tmp) / "report.json"
            p.write_text(
                json.dumps(_base_mission(start_battery_pct=26.0, exclusion_zones=[])),
                encoding="utf-8",
            )
            self.assertEqual(cli_main(["demo"]), 0)
            self.assertEqual(cli_main(["verify", "--input", str(p), "--format", "json", "--out", str(out_json)]), 0)
            payload = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(payload["status"], "WARN")
            self.assertEqual(cli_main(["verify", "--input", str(p), "--strict"]), 1)


if __name__ == "__main__":
    unittest.main()
