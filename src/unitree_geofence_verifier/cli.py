"""CLI entrypoint for Unitree Patrol Waypoint & Geofence Verifier."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List, Optional

from .verifier import (
    PLATFORM_PROFILES,
    build_demo_mission_json,
    verify_mission_file,
    verify_mission_json_text,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="unitree-geofence-verify",
        description="Zero-dependency Unitree Go2/B2/B2-W 2D/3D patrol waypoint, polygon geofence & RTH battery verifier.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_verify = sub.add_parser("verify", help="Verify a patrol mission JSON file.")
    p_verify.add_argument("--input", "-i", required=True, help="Path to patrol mission .json file.")
    p_verify.add_argument("--profile", choices=sorted(PLATFORM_PROFILES), help="Override platform profile.")
    p_verify.add_argument("--max-slope-deg", type=float, help="Override slope degree limit.")
    p_verify.add_argument("--max-step-m", type=float, help="Override single-leg vertical dz cap (m).")
    p_verify.add_argument("--min-reserve-pct", type=float, default=20.0, help="Minimum end-of-mission SoC reserve % (default 20).")
    p_verify.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as REJECT.")
    p_verify.add_argument("--format", choices=["text", "json"], default="text")
    p_verify.add_argument("--out", help="Optional output file path.")

    p_demo = sub.add_parser("demo", help="Verify built-in healthy Unitree B2 substation patrol demo mission.")
    p_demo.add_argument("--format", choices=["text", "json"], default="text")
    p_demo.add_argument("--out", help="Optional output file path.")
    return parser


def _emit(payload: str, out_path: Optional[str]) -> None:
    if out_path:
        dest = Path(out_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "demo":
            report = verify_mission_json_text(build_demo_mission_json())
            strict_fail = False
        else:
            report = verify_mission_file(
                args.input,
                profile=args.profile,
                max_slope_deg=args.max_slope_deg,
                max_step_m=args.max_step_m,
                min_reserve_pct=args.min_reserve_pct,
            )
            strict_fail = bool(args.strict and report.status == "WARN")
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    output = json.dumps(report.to_dict(), indent=2, ensure_ascii=False) if args.format == "json" else report.to_text()
    _emit(output, getattr(args, "out", None))

    if report.status == "REJECT" or strict_fail:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
