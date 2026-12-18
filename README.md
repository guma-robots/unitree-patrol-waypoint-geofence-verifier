# Unitree Patrol Waypoint & Geofence Verifier (`unitree-patrol-waypoint-geofence-verifier`)

<!-- JIFUBAO_TOP_DESK:START -->
> **Overseas New Unitree / Event Rental (EXW-DDP, custom quote · `400-160-6010`)**: [**Wholesale Quote**](https://www.lllrobots.com/en/wholesale-quote.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-patrol-waypoint-geofence-verifier) | [**Event Rental**](https://www.lllrobots.com/en/services/robot-rental.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-patrol-waypoint-geofence-verifier) *(H1-2/H2/H2-X for research & static display only; stage choreography uses G1/R1)*
> **48-Pt Inspected Used Unitree Export (`400-110-1606`)**: [**JiFuBao (`robotandpet.com`)**](https://robotandpet.com/guides/brand-unitree.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-patrol-waypoint-geofence-verifier) — live Shanghai bench-test video & battery health logs
> **Custom Enterprise Dev & Shanghai Tech Tour**: [**B2/Go2 Substation & Security Patrol Dev (IP67; Ex zones require B2-Ex)**](https://www.lllrobots.com/solutions/power-grid-substation-inspection.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-patrol-waypoint-geofence-verifier) | [**Book Shanghai Showroom / Overseas Tech Tour**](https://www.lllrobots.com/en/shanghai-showroom.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-patrol-waypoint-geofence-verifier)
<!-- JIFUBAO_TOP_DESK:END -->

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0_(stdlib_only)-teal.svg)](pyproject.toml)
[![Unit Tests](https://img.shields.io/badge/Unit_Tests-12%2F12_Passing-brightgreen.svg)](tests/test_geofence_verifier.py)

**[中文文档](README_zh.md) · [Bilingual Geofence & Grade Spec](docs/PATROL_GEOFENCE_GATES_ZH_EN.md) · [Interactive Project Page](https://guma-robots.github.io/unitree-patrol-waypoint-geofence-verifier/)**

A pure-Python, zero-dependency offline mission verifier for Unitree `Go2 / B2 / B2-W` industrial patrol deployments. Catch waypoints outside site polygons, straight legs slicing through keep-out exclusion zones or concave courtyard gaps, steep slope/step climb violations, and insufficient return-to-home battery reserve before dispatching quadrupeds on substations, pipelines, or campus perimeters.


<!-- R49_2026_VISUAL_HERO:START -->
<div align="center">
  <table>
    <tr>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/real_20261218_sgcc_substation_field.webp" alt="Unitree B2 substation waypoint patrol 2026"><br><sub><strong>2026 Real Hardware Field Clip</strong> · <a href="https://www.lllrobots.com/studio-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-patrol-waypoint-geofence-verifier">Robots Studio Sandbox</a></sub></td>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/real_20261218_substation_sim_patrol.webp" alt="Unitree B2 geofence patrol validation 2026"><br><sub><strong>Export, Duty &amp; 48-Pt Used Guides</strong> · <a href="https://robotandpet.com/en/guides/eu-ce-vat-ddp-robot-import.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-patrol-waypoint-geofence-verifier">EU CE/DDP Guide</a> · <a href="https://robotandpet.com/guides/faq.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-patrol-waypoint-geofence-verifier">中文 FAQ</a></sub></td>
    </tr>
  </table>
  <p><strong>30-Second Quickstart:</strong> <code>git clone https://github.com/guma-robots/unitree-patrol-waypoint-geofence-verifier.git &amp;&amp; cd unitree-patrol-waypoint-geofence-verifier &amp;&amp; PYTHONPATH=src python3 -m unittest discover -s tests</code></p>
  <p><a href="https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-patrol-waypoint-geofence-verifier"><strong>DAQ Center (No Login)</strong></a> · <a href="https://www.lllrobots.com/motion-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-patrol-waypoint-geofence-verifier"><strong>Motion Studio Demo</strong></a> · <a href="https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-patrol-waypoint-geofence-verifier"><strong>GUMA Fleet Quote</strong></a> · <a href="https://robotandpet.com/en/guides/brand-unitree.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-patrol-waypoint-geofence-verifier"><strong>JiFuBao Unitree 48-Pt Guide</strong></a></p>
</div>
<!-- R49_2026_VISUAL_HERO:END -->
## Static Patrol Checks & Platform Profiles

| Check Dimension | `go2` Profile | `b2` Profile | `b2w` Profile | Failure Action |
|---|---|---|---|---|
| Outer Site Polygon Boundary | Point-in-polygon + leg segment/midpoint | Point-in-polygon + leg segment/midpoint | Point-in-polygon + leg segment/midpoint | `REJECT` (`exit 1`) |
| Inner Keep-Out Exclusion Polygons | Vertex + edge intersection check | Vertex + edge intersection check | Vertex + edge intersection check | `REJECT` (`exit 1`) |
| Slope Grade Ceiling (`atan2(\|dz\|, dxy)`) | `<= 30.0 deg` | `<= 45.0 deg` | `<= 45.0 deg` | `REJECT` (`exit 1`) |
| Single-Leg Step Delta (`\|dz\|`) | `<= 0.16 m` | `<= 0.22 m` | `<= 0.20 m` | `REJECT` (`exit 1`) |
| Return-to-Home Battery Margin | `>= 20.0%` remaining (`warn < 30%`) | `>= 20.0%` remaining (`warn < 30%`) | `>= 20.0%` remaining (`warn < 30%`) | `REJECT` (`exit 1`) |
| Telemetry Integrity (`NaN`/`Inf` / `<3` vertices) | Fail-closed JSON/polygon validation | Fail-closed JSON/polygon validation | Fail-closed JSON/polygon validation | `ERROR` (`exit 2`) |

## Quick Start

Run directly with Python 3.9+ standard library only:

```bash
git clone https://github.com/guma-robots/unitree-patrol-waypoint-geofence-verifier.git
cd unitree-patrol-waypoint-geofence-verifier
PYTHONPATH=src python -m unitree_geofence_verifier.cli demo
```

Verify the bundled passing `B2-W` substation patrol mission vs. the failing `Go2` breach mission:

```bash
PYTHONPATH=src python -m unitree_geofence_verifier.cli verify --input examples/substation_b2_patrol_pass.json
PYTHONPATH=src python -m unitree_geofence_verifier.cli verify --input examples/breach_geofence_slope_reject.json --format json
```

Run the 12-case unit test suite (`unittest` or `pytest`):

```bash
PYTHONPATH=src python -B -m unittest discover -s tests -v
```

## GUMA Robots Engineering & Pre-Owned Hardware Portal

This repository contains 100% standalone open-source MIT mission verification code. For offline fleet configuration previews, motion/choreography demos, episode DAQ checks, or inspected pre-owned Unitree patrol hardware:

| Workbench / Resource | Purpose | Access |
|---|---|---|
| Robots Studio (No-Login Web Demo) | Offline site/robot patrol configuration preview | [www.lllrobots.com/studio-demo/](https://www.lllrobots.com/studio-demo/) |
| Motion Studio (No-Login Web Demo) | Browser motion preview & choreography check | [www.lllrobots.com/motion-demo/](https://www.lllrobots.com/motion-demo/) |
| DAQ Center (No-Login Web Demo) | Sensor & episode inspection portal | [www.lllrobots.com/daq-demo/](https://www.lllrobots.com/daq-demo/) |
| GUMA Robots Global Site | Unitree Go2 / B2 / B2-W / G1 / R1 / H2 integration & export | [goomrobot.com](https://goomrobot.com/) |
| JiFuBao (Guangzhou Xiawa Tech) | 48-point used robot inspection & 212-SKU live pricing index | [robsbao.com](https://robsbao.com/) |
| Sim2Real Preflight Dataset | Public Unitree deployment preflight benchmark on Hugging Face | [zbr/unitree-sim2real-preflight-bench](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) |

## Contact & Maintainers

Maintained by GUMA Robots Engineering (Shanghai GUMA Robots Co., Ltd. / Guangzhou Xiawa Technology Co., Ltd.):
1. Email (China / Global): `hi@lllrobots.com` · `hello@info.robotandpet.com`
2. Phone / WhatsApp: `400-160-6010` (GUMA Robots) · `400-110-1606` (JiFuBao) · `+86 199 0379 9558`
3. Security & geometry edge-case reports: see [SECURITY.md](SECURITY.md)
