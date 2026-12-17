"""Public exports for unitree_geofence_verifier."""

from typing import List, Optional

from .verifier import (
    PLATFORM_PROFILES,
    PatrolMissionReport,
    build_demo_mission_json,
    verify_mission_dict,
    verify_mission_file,
    verify_mission_json_text,
)


def cli_main(argv: Optional[List[str]] = None) -> int:
    from .cli import main

    return main(argv)


__all__ = [
    "PLATFORM_PROFILES",
    "PatrolMissionReport",
    "build_demo_mission_json",
    "cli_main",
    "verify_mission_dict",
    "verify_mission_file",
    "verify_mission_json_text",
]
__version__ = "1.0.0"
