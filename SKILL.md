---
name: network-config-validator
description: Validates active configurations and operational states of network devices (NTP servers, OSPF neighbors) on Cisco IOS-XE, Cisco NX-OS, and Arista cEOS using pyATS. Use when configuration compliance or routing states need to be verified.
---

# Network Configuration Validator

Use this skill to deterministically validate live configurations and routing protocols on network devices (Cisco IOS-XE, NX-OS, Arista cEOS) via pyATS.

## Prerequisites & Security

- Execute all scripts using `uv run --project /Users/tom/.config/opencode/skills/network-config-validator python -W ignore` so the skill's isolated Python environment is used automatically and deprecation warnings do not pollute the JSON output.
- **Read-Only Rule:** Read a `testbed.yaml` strictly to look up device names (`devices`). Never modify credentials or environment variables (`%ENV{...}`).

## Available Validations

### 1. NTP Server Validation

Checks across vendors (via `device.learn("ntp")`) whether all required NTP servers are configured on a target device.

```bash
uv run --project /Users/tom/.config/opencode/skills/network-config-validator \
  python -W ignore /Users/tom/.config/opencode/skills/network-config-validator/scripts/validate_ntp_servers.py \
  --testbed <PATH_TO_TESTBED_YAML> \
  --device <DEVICE_NAME> \
  --servers <IP_1> <IP_2>
```

### 2. OSPF Neighbor Validation

Checks across vendors (via `device.learn("ospf")`) whether all expected OSPF neighbors (by Router ID) are established and in the `full` state.

```bash
uv run --project /Users/tom/.config/opencode/skills/network-config-validator \
  python -W ignore /Users/tom/.config/opencode/skills/network-config-validator/scripts/validate_ospf_neighbors.py \
  --testbed <PATH_TO_TESTBED_YAML> \
  --device <DEVICE_NAME> \
  --neighbors <ROUTER_ID_1> <ROUTER_ID_2>
```

## Interpreting Results

- **Exit Code 0 (`"compliant": true`):** All expected requirements are met.
- **Exit Code 1 (`"compliant": false`):** Deviation detected. Inspect the JSON fields (e.g., `missing_servers`, `missing_neighbors`, `degraded_neighbors`) and clearly explain to the user what is missing or which state (e.g., `exstart`, `2way`) a neighbor is stuck in.
- **Exit Code 2 (`"error"`):** Connection, authentication, or parsing error. Run the **Self-Test** below to verify the runtime environment if the cause is unclear.

---

## Self-Test (Offline Diagnostics)

Run this self-test if a script unexpectedly exits with `Exit Code 2` or to verify that `uv`, `pyATS`, and `Genie` are working properly without live network hardware.

### Step 1: Verify Python Environment & Imports

```bash
uv run --project /Users/tom/.config/opencode/skills/network-config-validator \
  python -W ignore -c "import genie.testbed, unicon; print('OK: pyATS & Genie ready')"
```

### Step 2: Test NTP Validator Against Simulated Device

```bash
uv run --project /Users/tom/.config/opencode/skills/network-config-validator \
  python -W ignore /Users/tom/.config/opencode/skills/network-config-validator/scripts/validate_ntp_servers.py \
  --testbed /Users/tom/.config/opencode/skills/network-config-validator/assets/mock/testbed_mock.yaml \
  --device Mock-Router-1 \
  --servers 10.0.0.1 10.0.0.2
```

- **Expected Result:** Exit Code `1`, `"compliant": false`, `10.0.0.1` listed under `configured_servers`, and `10.0.0.2` listed under `missing_servers`.

### Step 3: Test OSPF Validator Against Simulated Device

```bash
uv run --project /Users/tom/.config/opencode/skills/network-config-validator \
  python -W ignore /Users/tom/.config/opencode/skills/network-config-validator/scripts/validate_ospf_neighbors.py \
  --testbed /Users/tom/.config/opencode/skills/network-config-validator/assets/mock/testbed_mock.yaml \
  --device Mock-Router-1 \
  --neighbors 10.255.0.2 10.255.0.3
```

- **Expected Result:** Exit Code `1`, `"compliant": false`, `10.255.0.2` reported as `"full"`, and `10.255.0.3` listed under `degraded_neighbors` with `"current_state": "exstart"`.
