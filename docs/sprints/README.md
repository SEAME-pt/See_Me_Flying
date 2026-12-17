---
title: Sprints Overview
---
# 🎯 Autonomous Drone — Sprints

This document serves as the central planning and progress tracking guide for the Autonomous Drone project. It provides an overview of sprint objectives, timelines, and links to the documentation produced throughout the development process.

The project follows an iterative development approach, with each sprint lasting approximately two weeks.

## 🔗 Sprints

| Sprint                                                | Period               | Documentation             |
| ----------------------------------------------------- | -------------------- | ------------------------- |
| **Sprint 0** — Onboarding & Baseline                  | 6 Oct – 16 Oct 2026  | [Sprint 0](sprint_0.md) |
| **Sprint 1** — Telemetry, Simulation & Video          | 19 Oct – 1 Nov 2026  | [Sprint 1](sprint_1.md) |
| **Sprint 2** — Sensors, Real Telemetry & Test Logs    | 2 Nov – 13 Nov 2026  | [Sprint 2](sprint_2.md) |
| **Sprint 3** — Repo Restructure, Sim Automation & CV | 16 Nov – 27 Nov 2026 | [Sprint 3](sprint_3.md) |
| **Sprint 4** — Toward the First Flight                | 30 Nov – 11 Dec 2026 | [Sprint 4](sprint_4.md) |

## 🔗 Sprint Roadmap

### ✔️ Sprint 0 — Onboarding & Baseline

**Focus:** Development environment setup, Git workflow, ROS 2 fundamentals, team organization, and initial hardware teardown and analysis.

**Documentation:** [Sprint 0](sprint_0.md)

### ✔️ Sprint 1 — Telemetry, Simulation & Video

**Focus:** INAV telemetry over Wi-Fi, the simulation stack with teleoperation, FPV video into ROS, and CI.

**Documentation:** [Sprint 1](sprint_1.md)

### ✔️ Sprint 2 — Sensors, Real Telemetry & Test Logs

**Focus:** ROS reads the real drone over Wi-Fi and the link is measured; Sprint 1 onto `main`; MTF-02P chosen; simulated sensors and estimator; test logs.

**Documentation:** [Sprint 2](sprint_2.md)

### ✔️ Sprint 3 — Repo Restructure, Sim Automation & Computer Vision

**Focus:** one-Makefile repo, MTF-02P fitted, motor music through ROS, automated sim tests, and the computer vision groundwork.

**Documentation:** [Sprint 3](sprint_3.md)

### ✔️ Sprint 4 — Toward the First Flight

**Focus:** failsafe, flight recording and the thrust ramp; the sim built from measured values; object recognition and turning toward a target.

**Documentation:** [Sprint 4](sprint_4.md)

---

*Project documentation is updated throughout each sprint. Where things stand today: [Status and roadmap](../../README.md#status-and-roadmap).*

# Tags

#sprints
