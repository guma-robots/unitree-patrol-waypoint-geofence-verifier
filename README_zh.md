# 宇树巡检航点与电子围栏静态核验工具 (`unitree-patrol-waypoint-geofence-verifier`)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0_(stdlib_only)-teal.svg)](pyproject.toml)
[![Unit Tests](https://img.shields.io/badge/Unit_Tests-12%2F12_Passing-brightgreen.svg)](tests/test_geofence_verifier.py)

**[English README](README.md) · [中英双语围栏与坡度规范](docs/PATROL_GEOFENCE_GATES_ZH_EN.md) · [在线项目页](https://guma-robots.github.io/unitree-patrol-waypoint-geofence-verifier/)**

零第三方依赖的纯 Python 离线巡检任务静态核验 CLI，面向宇树 `Go2 / B2 / B2-W` 变电站、管廊、石化园区断网巡检部署团队。下发任务到机器狗前直接拦截越出厂区外围栏航点、直线航段横穿禁区多边形或 U 型凹多边形悬空区、超坡度/单步高差越障违例，以及返航电量冗余不足的风险。

## 默认机型物理包络与核验规则

| 检查维度 | `go2` 预设 | `b2` 预设 | `b2w` 预设 | 违例处理 |
|---|---|---|---|---|
| 厂区外边界多边形围栏 | 顶点在界内 + 航段中点/跨边校验 | 顶点在界内 + 航段中点/跨边校验 | 顶点在界内 + 航段中点/跨边校验 | `REJECT`（退出码 `1`） |
| 内部禁行多边形禁区 | 顶点落入 + 航段直线穿区交点校验 | 顶点落入 + 航段直线穿区交点校验 | 顶点落入 + 航段直线穿区交点校验 | `REJECT`（退出码 `1`） |
| 坡度角上限（`atan2(\|dz\|, dxy)`） | `<= 30.0°` | `<= 45.0°` | `<= 45.0°` | `REJECT`（退出码 `1`） |
| 单段垂直高差上限（`\|dz\|`） | `<= 0.16 m` | `<= 0.22 m` | `<= 0.20 m` | `REJECT`（退出码 `1`） |
| 返航最低余电冗余 | 结束剩余 `>= 20.0%`（`< 30%` 告警） | 结束剩余 `>= 20.0%`（`< 30%` 告警） | 结束剩余 `>= 20.0%`（`< 30%` 告警） | `REJECT`（退出码 `1`） |
| 数据完整性（Fail-Closed） | 拦截 `NaN`/`Inf`、`< 3` 顶点多边形 | 拦截 `NaN`/`Inf`、`< 3` 顶点多边形 | 拦截 `NaN`/`Inf`、`< 3` 顶点多边形 | 报错退出（退出码 `2`） |

## 快速上手

只需 Python 3.9+ 标准库即可直接运行：

```bash
git clone https://github.com/guma-robots/unitree-patrol-waypoint-geofence-verifier.git
cd unitree-patrol-waypoint-geofence-verifier
PYTHONPATH=src python -m unitree_geofence_verifier.cli demo
```

分别实测仓库自带的 `B2-W` 变电站合格巡检路线与 `Go2` 越界超坡故障样本：

```bash
PYTHONPATH=src python -m unitree_geofence_verifier.cli verify --input examples/substation_b2_patrol_pass.json
PYTHONPATH=src python -m unitree_geofence_verifier.cli verify --input examples/breach_geofence_slope_reject.json --format json
```

运行 12 项单元测试：

```bash
PYTHONPATH=src python -B -m unittest discover -s tests -v
```

## 工程平台与二手机型核验入口

本仓库全部代码均为 MIT 开源静态巡检路线核验工具。如需体验断网巡检场景配置、运动预览或评估二手机型，可访问以下官方公开站点：

| 平台入口 | 用途说明 | 链接 |
|---|---|---|
| Robots Studio 免登录演示 | 宇树整机与巡检场景离线配置预览 | [www.lllrobots.com/studio-demo/](https://www.lllrobots.com/studio-demo/) |
| Motion Studio 免登录演示 | 动作序列预览与运动核验 | [www.lllrobots.com/motion-demo/](https://www.lllrobots.com/motion-demo/) |
| DAQ Center 免登录演示 | 遥操与数采回合质检工作台 | [www.lllrobots.com/daq-demo/](https://www.lllrobots.com/daq-demo/) |
| 鼓马机器人出海站 | Unitree Go2 / B2 / B2-W / G1 / R1 / H2 整机出口与集采 | [goomrobot.com](https://goomrobot.com/) |
| 机复宝（广州夏蛙科技） | 48 项二手具身验机与 212 款实时行情 | [robsbao.com](https://robsbao.com/) |
| Hugging Face 基准数据集 | 公开 Unitree Sim2Real 预检数据集卡 | [zbr/unitree-sim2real-preflight-bench](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) |

## 联系与维护团队

由上海鼓马机器人有限公司 / 广州夏蛙科技有限公司工程团队维护：
1. 官方邮箱：`hi@lllrobots.com` · `hello@info.robotandpet.com`
2. 咨询热线：`400-160-6010`（鼓马机器人） · `400-110-1606`（机复宝） · WhatsApp `+86 199 0379 9558`
3. 安全或几何边界问题反馈：见 [SECURITY.md](SECURITY.md)
