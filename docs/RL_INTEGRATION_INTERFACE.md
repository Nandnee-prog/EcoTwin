# EcoTwin RL Integration Interface (Backend, Frontend & Member 1 SUMO)

## 1. Provisional Telemetry Schema (For Member 3 Backend / Member 4 Dashboard)

Every `env.step()` returns `info["telemetry"]` matching `DashboardTelemetrySnapshot`:

```json
{
  "junction_id": "A1",
  "simulation_time_s": 5.0,
  "vehicle_count": 12,
  "average_speed_kmh": 27.94,
  "waiting_time_s": 4.21,
  "queue_length": 11,
  "throughput_veh": 3,
  "co2_emissions_g": 68.42,
  "current_phase": 0,
  "signal_state": "GggrrrGGg",
  "selected_action": 0,
  "reward": 0.04312,
  "data_source": "mock"
}
```

> **Note:** Member 4's frontend code was **not** present on `origin/feature/frontend-dashboard` during the audit. This schema is therefore **provisional** and should be confirmed with Member 3 (FastAPI/WebSockets) and Member 4 (React/Leaflet dashboard) before locking an API contract.

## 2. Field Definitions

- `data_source`: `"mock"` (offline surrogate simulator) or `"sumo"` (live TraCI). Frontends should always display a clear badge when `"mock"` is active.
- `co2_emissions_g`: grams emitted during the decision interval (simulated vehicle estimates).
- `selected_action`: `0` (green phase 0) or `1` (green phase 2). Never a yellow phase.
- `current_phase`: actual active SUMO phase index (`0`, `1`, `2`, `3`) including yellow clearance phases.

## 3. Member 1 SUMO Integration Checklist

| Requirement | Status | Notes |
|---|---|---|
| A1 incoming lane deduplication | Implemented & mock-tested | `set(getControlledLanes("A1"))` yields 3 unique lanes |
| A1-specific speed, waiting, queue | Implemented & mock-tested | Calculated strictly on A1 incoming lanes |
| CO₂ unit conversion (`mg/s` → `g`) | Implemented & mock-tested | Divided by `1000.0` per 1-second tick |
| Safe yellow clearance (`3 s`) & min green (`5 s`) | Implemented & tested | `SafeSignalTransitionManager` |
| Single-instance TraCI lifecycle | Implemented & mock-tested | Named `traci_label`, clean `close()` |
| Live SUMO 1.29.0 execution | **Blocked locally** | SUMO binary not installed on this computer |
| `A1 linkIndex=6` safety sign-off | **Pending Member 1** | Flagged and gated by `SumoTraCIBackend` |
| `INTEGRATION_READINESS_REPORT.md` & `SUMO_GYMNASIUM_INTERFACE_DRAFT.md` | **Missing in remote branch** | Not pushed to `origin/member-1-sumo` yet |
