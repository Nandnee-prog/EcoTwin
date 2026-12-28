# EcoTwin – Signal Movement Safety Review

- **Date:** December 28, 2026
- **Project:** `D:\EcoTwin`
- **Branch:** `member-1-sumo`
- **Module:** Member 1 – SUMO Traffic Simulation
- **Status:** Inspection & documentation complete — **no existing Python, XML, route, or `.sumocfg` files modified**

> **Labeling Convention**
> - **Verified:** Confirmed directly from `eco_twin_signals_v2.net.xml`, existing docs, or Git output.
> - **Potential Conflict:** Conflicting movement pair identified in SUMO's `<request foes="...">` matrix where both movements are non-red simultaneously.
> - **Unresolved:** Insufficient evidence (e.g., no runtime collision/GUI/spillback test or engineering review yet) to declare the movement safe.

---

## 1. Purpose and Scope

This report inspects three flagged always-green right-turn signal movements at T-junctions **`A1`**, **`B0`**, and **`C1`** before enabling Reinforcement Learning (RL) control on junction `A1`:
- **`A1` – `linkIndex=6`**
- **`B0` – `linkIndex=3`**
- **`C1` – `linkIndex=0`**

It also records the **proposed** initial A1 RL interface decisions and the recommendation for preserving the existing `actuated` A1 program as a baseline. No signal programs were modified and no RL control was implemented.

---

## 2. Network and Signal Files Inspected

### Verified
- [eco_twin_signals_v2.net.xml](network/eco_twin_signals_v2.net.xml) — `<tlLogic>`, `<junction>` / `<request>` (`response`, `foes`, `cont`), and `<connection>` elements for `A1`, `B0`, and `C1`.
- [INTEGRATION_READINESS_REPORT.md](INTEGRATION_READINESS_REPORT.md) — Day 1 readiness findings.
- [SUMO_GYMNASIUM_INTERFACE_DRAFT.md](SUMO_GYMNASIUM_INTERFACE_DRAFT.md) — Day 2 draft integration interface.
- Git state verified prior to writing: branch `member-1-sumo`, clean working tree.

---

## 3. A1 `linkIndex=6` Findings

### Verified
- **Movement:** `A0A1_0` → `A1B1_0` (South → East, right turn, `dir="r"`, `via=":A1_6_0"`, connection `state="O"`).
- **Signal program:** `<tlLogic id="A1" type="actuated" programID="0" offset="0">`, 4 phases, no all-red phase.
- **State across all phases:**

| Phase | Full State String | `linkIndex=6` | Duration (s) | Signal Condition |
|---:|---|:---:|---:|---|
| `0` | `GggrrrGGg` | **`G`** | `42` (`minDur=5`, `maxDur=50`) | Protected priority green |
| `1` | `yyyrrrGyy` | **`G`** | `3` | Protected priority green (during yellow) |
| `2` | `rrrGGgGrr` | **`G`** | `42` (`minDur=5`, `maxDur=50`) | Protected priority green |
| `3` | `rrryyyGrr` | **`G`** | `3` | Protected priority green (during yellow) |

- **SUMO `<request index="6">`:** `response="000000000"` (yields to **none**), `cont="0"`, `foes="000100010"` (conflicts with `linkIndex=1` and `linkIndex=5`).

### Potential Conflict
Both foe movements merge into the **same single outgoing lane (`A1B1_0`)** and are permissive (`g` / `y`, connection `state="o"`) while `linkIndex=6` is `G`:

| Foe `linkIndex` | Movement | Direction | Conn `state` | States (Phases `0..3`) | Overlap with `linkIndex=6` (`G`) |
|---:|---|---|---:|---|---|
| `1` | `A2A1_0` → `A1B1_0` | `l` (N → E left) | `o` | `g`, `y`, `r`, `r` | Both green in phase `0`; foe yellow in phase `1` |
| `5` | `B1A1_0` → `A1B1_0` | `t` (E U-turn) | `o` | `r`, `r`, `g`, `y` | Both green in phase `2`; foe yellow in phase `3` |

### Status: **Unresolved**
In SUMO's priority model, `linkIndex=6` has priority over the two permissive (`g`) foes. However, a `G` character alone does **not** prove safety under heavy traffic, aggressive lane/merge behavior, yellow-clearance timing, or downstream spillback on `A1B1_0`.

---

## 4. B0 `linkIndex=3` Findings

### Verified
- **Movement:** `C0B0_0` → `B0B1_0` (East → North, right turn, `dir="r"`, `via=":B0_3_0"`, connection `state="O"`).
- **Signal program:** `<tlLogic id="B0" type="actuated" programID="0" offset="0">`, 4 phases, no all-red phase.
- **State across all phases:**

| Phase | Full State String | `linkIndex=3` | Duration (s) | Signal Condition |
|---:|---|:---:|---:|---|
| `0` | `rrrGGgGgg` | **`G`** | `42` (`minDur=5`, `maxDur=50`) | Protected priority green |
| `1` | `rrrGyyyyy` | **`G`** | `3` | Protected priority green (during yellow) |
| `2` | `GGgGrrrrr` | **`G`** | `42` (`minDur=5`, `maxDur=50`) | Protected priority green |
| `3` | `yyyGrrrrr` | **`G`** | `3` | Protected priority green (during yellow) |

- **SUMO `<request index="3">`:** `response="000000000"` (yields to **none**), `cont="0"`, `foes="010000100"` (conflicts with `linkIndex=2` and `linkIndex=7`).

### Potential Conflict
Both foe movements merge into the **same single outgoing lane (`B0B1_0`)** while `linkIndex=3` is `G`:

| Foe `linkIndex` | Movement | Direction | Conn `state` | States (Phases `0..3`) | Overlap with `linkIndex=3` (`G`) |
|---:|---|---|---:|---|---|
| `2` | `B1B0_0` → `B0B1_0` | `t` (N U-turn) | `o` | `r`, `r`, `g`, `y` | Both green in phase `2`; foe yellow in phase `3` |
| `7` | `A0B0_0` → `B0B1_0` | `l` (W → N left) | `o` | `g`, `y`, `r`, `r` | Both green in phase `0`; foe yellow in phase `1` |

### Status: **Unresolved**
Same structural pattern as `A1`: priority right turn with permissive foes sharing one outgoing lane and no runtime collision/spillback verification yet.

---

## 5. C1 `linkIndex=0` Findings

### Verified
- **Movement:** `C2C1_0` → `C1B1_0` (North → West, right turn, `dir="r"`, `via=":C1_0_0"`, connection `state="O"`).
- **Signal program:** `<tlLogic id="C1" type="actuated" programID="0" offset="0">`, 4 phases, no all-red phase.
- **State across all phases:**

| Phase | Full State String | `linkIndex=0` | Duration (s) | Signal Condition |
|---:|---|:---:|---:|---|
| `0` | `GGgGggrrr` | **`G`** | `42` (`minDur=5`, `maxDur=50`) | Protected priority green |
| `1` | `Gyyyyyrrr` | **`G`** | `3` | Protected priority green (during yellow) |
| `2` | `GrrrrrGGg` | **`G`** | `42` (`minDur=5`, `maxDur=50`) | Protected priority green |
| `3` | `Grrrrryyy` | **`G`** | `3` | Protected priority green (during yellow) |

- **SUMO `<request index="0">`:** `response="000000000"` (yields to **none**), `cont="0"`, `foes="100010000"` (conflicts with `linkIndex=4` and `linkIndex=8`).

### Potential Conflict
Both foe movements merge into the **same single outgoing lane (`C1B1_0`)** while `linkIndex=0` is `G`:

| Foe `linkIndex` | Movement | Direction | Conn `state` | States (Phases `0..3`) | Overlap with `linkIndex=0` (`G`) |
|---:|---|---|---:|---|---|
| `4` | `C0C1_0` → `C1B1_0` | `l` (S → W left) | `o` | `g`, `y`, `r`, `r` | Both green in phase `0`; foe yellow in phase `1` |
| `8` | `B1C1_0` → `C1B1_0` | `t` (W U-turn) | `o` | `r`, `r`, `g`, `y` | Both green in phase `2`; foe yellow in phase `3` |

### Status: **Unresolved**
Same structural pattern as `A1` and `B0`.

---

## 6. Movement Conflict Evidence and Unresolved Questions

### Verified Pattern Across All Three Junctions
- `A1` (`linkIndex=6`), `B0` (`linkIndex=3`), and `C1` (`linkIndex=0`) are **symmetric T-junction always-green right turns** generated by SUMO with `response="000000000"` (priority) against two permissive (`g`, `state="o"`) merging movements (one left turn and one U-turn) onto a **single outgoing lane**.
- In SUMO's XML, these are **not** unprotected red-light violations; SUMO encodes explicit yielding on the left-turn and U-turn foes.
- All three junctions lack an **all-red clearance phase** and keep the right turn `G` during yellow phases (`1` and `3`).

### What Remains Unresolved (Why Safety Is Not Declared)
1. **No runtime collision/conflict test:** XML `<request>` rules alone do not confirm whether `high_traffic.rou.xml` triggers collisions, emergency braking, teleports, or internal-junction blocking inside `:A1_*`, `:B0_*`, or `:C1_*`.
2. **Real-world safety vs. simulation convention:** An always-green right turn sharing a single lane with permissive U-turns/left turns may be acceptable in idealized SUMO yielding, yet undesirable in real-world traffic engineering without channelization or slip lanes.
3. **Yellow-phase behavior:** Keeping `linkIndex=6` (and `B0`/`C1` equivalents) `G` during yellow phases `1` and `3` breaks naive `"Gg"` green-phase checks in software (verified earlier in `AdaptiveSignalController`).
4. **Outgoing-lane spillback:** Heavy queues on `A1B1_0`, `B0B1_0`, or `C1B1_0` could block internal junctions and cause deadlock or starvation of yielding foes.

### Additional Verification Needed
- Run a baseline SUMO simulation (with `--collision.action warn` / `--collision.check-junctions`) and inspect `A1`, `B0`, `C1` visually in `sumo-gui` under both `medium_traffic` and `high_traffic`.
- Inspect whether `medium_traffic.rou.xml` and `high_traffic.rou.xml` actually include vehicles using the U-turn/left-turn foe movements.
- Team decision on whether to retain SUMO's always-green right turn or generate a revised protected signal plan in a **separate** network file (without overwriting `eco_twin_signals_v2.net.xml`).

---

## 7. A1 RL Interface Decisions (Proposed — Pending Final Confirmation & Safety Approval)

> **Important:** All items below are **proposed interface decisions** pending final team confirmation and safety approval. None are implemented yet.

| Parameter | Proposed Decision | Status |
|---|---|---|
| **Decision interval** | `5` simulation seconds | Proposed / Pending Confirmation |
| **Minimum green duration** | `5` seconds | Proposed / Pending Confirmation |
| **Yellow clearance duration** | `3` seconds | Proposed / Pending Confirmation |
| **Action `0`** | Target green phase `0` (`GggrrrGGg`, N–S) | Proposed / Pending Confirmation |
| **Action `1`** | Target green phase `2` (`rrrGGgGrr`, East) | Proposed / Pending Confirmation |
| **Queue metric** | Halted vehicle count per incoming lane (`A2A1_0`, `B1A1_0`, `A0A1_0`) | Proposed / Pending Confirmation |
| **Waiting time metric** | Average current waiting time in seconds | Proposed / Pending Confirmation |
| **CO₂ metric** | Three incoming A1 lanes (`A2A1_0`, `B1A1_0`, `A0A1_0`), accumulated using `rate_mg_s * step_length_s` | Proposed / Pending Confirmation |
| **Development scenario** | Medium traffic (`signal_simulation.sumocfg` / `medium_traffic.rou.xml`) | Proposed / Pending Confirmation |
| **Evaluation scenario** | High traffic (`high_traffic_signals.sumocfg` / `high_traffic.rou.xml`) | Proposed / Pending Confirmation |
| **Episode duration** | `300` seconds | Proposed / Pending Confirmation |
| **Other junctions (`B0`, `B1`, `C1`)** | Retain their existing `actuated` programs during A1-only RL training | Proposed / Pending Confirmation |

---

## 8. Actuated vs. Externally Controlled Signal Program Recommendation

### Recommendation (Proposed — Do Not Modify Existing XML)
- **Preserve the existing `actuated` A1 program (`programID="0"` in `eco_twin_signals_v2.net.xml`) as the baseline** for reproducible Baseline vs. Adaptive vs. RL comparisons.
- **Investigate a separate externally controlled A1 signal sequence** (e.g., a separate `static` program or dedicated RL-controlled network/additional file) for RL episodes so SUMO's internal actuation does not fight external TraCI switching decisions.
- **Single-controller guarantee:** Ensure **only one controller** commands `A1` during any episode (never run `AdaptiveSignalController` or internal actuation concurrently with the RL agent on `A1`).
- **No modifications made:** Existing `<tlLogic id="A1">` in `eco_twin_signals_v2.net.xml` remains untouched.

---

## 9. Safety Approval Status

| Junction / Movement | Signal Condition | Foe Movements | Review Result | RL Integration Approval |
|---|---|---|---|---|
| `A1` – `linkIndex=6` (`A0A1_0 → A1B1_0`) | `G` in all 4 phases (`response=000000000`) | `1` (`A2A1_0→A1B1_0`, `g`/`y`), `5` (`B1A1_0→A1B1_0`, `g`/`y`) | **Unresolved** (Potential Conflict) | **Pending verification & team sign-off** |
| `B0` – `linkIndex=3` (`C0B0_0 → B0B1_0`) | `G` in all 4 phases (`response=000000000`) | `2` (`B1B0_0→B0B1_0`, `g`/`y`), `7` (`A0B0_0→B0B1_0`, `g`/`y`) | **Unresolved** (Potential Conflict) | Out of A1-only scope; keep existing program |
| `C1` – `linkIndex=0` (`C2C1_0 → C1B1_0`) | `G` in all 4 phases (`response=000000000`) | `4` (`C0C1_0→C1B1_0`, `g`/`y`), `8` (`B1C1_0→C1B1_0`, `g`/`y`) | **Unresolved** (Potential Conflict) | Out of A1-only scope; keep existing program |

**Overall status:** **Not yet approved for final RL deployment** until runtime conflict verification is completed and the team signs off on the A1 signal sequence.

---

## 10. Next Actions Before RL Integration

1. **Run a baseline collision & junction-check verification** in SUMO on `signal_simulation.sumocfg` and `high_traffic_signals.sumocfg` (inspecting warnings, teleports, and visual behavior at `A1`, `B0`, `C1` in `sumo-gui`).
2. **Verify route demand for foe movements** (`linkIndex=1,5` at `A1`, `2,7` at `B0`, `4,8` at `C1`) in `medium_traffic.rou.xml` and `high_traffic.rou.xml`.
3. **Obtain team sign-off** on keeping the always-green right turn vs. creating a separate protected A1 signal program file.
4. **Confirm all Section 7 proposed A1 RL interface decisions** with Member 2.
5. **Only after approval:** design and implement the separate externally controlled A1 RL sequence, safe transition wrapper (using explicit phase indices `0`/`1`/`2`/`3`, not `"Gg"` substring matching), per-lane queue/waiting/CO₂ helpers, and smoke tests.
