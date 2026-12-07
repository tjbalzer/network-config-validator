# AGENTS.md – Development Context for `network-config-validator`

This repository develops a deterministic **Network Configuration & Operational State Validator** based on **Cisco pyATS / Genie**, following the open **Agent Skills Standard (`SKILL.md`)**.

The skill is developed locally in this repository and subsequently synced to the global OpenCode skills directory (`/Users/tom/.config/opencode/skills/network-config-validator/`).

---

## 1. Architecture & Design Principles

* **Minimalist Stack:** Do **not** use MCP servers or heavy agent frameworks. Each validation module is a standalone Python CLI script under `scripts/` that relies solely on `pyats[full]` (Genie/Unicon) as its external dependency.
* **Multi-Vendor Support:** All scripts must support **Cisco IOS-XE**, **Cisco NX-OS**, and **Arista EOS / cEOS**. Always use **`device.learn("<feature>")`** (Genie Ops Models) rather than OS-specific `device.parse("show ...")` commands.
* **Strict Read-Only Operation:** Every `device.connect(...)` call must pass `init_exec_commands=[]` and `init_config_commands=[]` so Unicon never attempts to enter `configure terminal` on a device during connection initialization.
* **Clean JSON Output:** All scripts suppress Python warnings (`warnings.filterwarnings("ignore", category=DeprecationWarning)` and invocation via `python -W ignore`), output strictly valid JSON to `stdout`, and signal validation status via standard exit codes:
  * `0`: `"compliant": true` (all expected requirements met)
  * `1`: `"compliant": false` (deviation detected)
  * `2`: `"error"` (connection, authentication, or parsing error)

---

## 2. Directory Structure

```text
network-config-validator/
├── AGENTS.md                         # This file (context for OpenCode)
├── SKILL.md                          # Agent skill definition (relative paths in repo)
├── README.md                         # Project documentation
├── pyproject.toml                    # uv project (without [build-system] / src/!)
├── uv.lock                           # uv lockfile
├── scripts/
│   ├── validate_ntp_servers.py       # Validates NTP peers via device.learn("ntp")
│   └── validate_ospf_neighbors.py    # Validates OSPF neighbors & 'full' state via device.learn("ospf")
└── assets/
    └── mock/
        ├── testbed_mock.yaml         # Offline testbed (Unicon mock_device_cli)
        └── iosxe_mock_data.yaml      # Simulated CLI outputs for offline testing
```

---

## 3. Key Technical Details & Pitfalls

Strictly adhere to these findings from previous development when extending the codebase:

1. **No `src/` Directory & No `[build-system]` in `pyproject.toml`:**
   `uv` must not build this project as an installable Python package; it only manages dependencies (`pyats[full]`, `setuptools`). Do not add `[build-system]` or `[project.scripts]` sections to `pyproject.toml`.
2. **Do Not Use `attributes=[...]` Filters with `device.learn("ospf")`:**
   Using a partial `attributes` filter breaks Genie's internal mapping between `show ip ospf interface` and `show ip ospf neighbor detail`, resulting in empty output (`active_neighbors: {}`). Always call full `device.learn("ospf")`.
3. **Genie Ops Data Paths:**
   * **OSPF:** `ospf_info.get("vrf", {}) -> address_family -> ipv4 -> instance -> areas -> interfaces -> neighbors` (states are normalized to lowercase, e.g., `"full"`, `"exstart"`).
   * **NTP:** `ntp_info.get("vrf", {}) -> associations -> address` (not `associations -> vrf -> peer`).
4. **Unicon Mock-Device YAML Rules (`assets/mock/iosxe_mock_data.yaml`):**
   * Always start in `--state enable` and include `"enable": ""` as well as `"show version | include operating mode": "Router operating mode: Autonomous"` as dummy commands.
   * For CLI outputs starting with `*` (such as `show ntp associations`), use the YAML block indicator **`|2`** so the YAML parser does not interpret `*~` as a YAML alias.
   * In `testbed_mock.yaml`, `mock_device_cli` **does not expand tildes (`~`)**—specify `--mock_data_dir` either relative to the working directory (`assets/mock`) or as a full absolute path (`/Users/tom/...`).
5. **Always Set `learn_hostname=True` in `device.connect(...)`:**
   Containerlab and similar lab environments prepend topology prefixes to container/device names in `testbed.yaml` (e.g., `clab-agentic-ai-lab-preprod-spine1`), whereas the actual CLI prompt on the device uses the internal hostname (`preprod-spine1#`). Without `learn_hostname=True`, Unicon fails with `Invalid hostname detected` / `Failed while bringing device to "any" state`. Every `device.connect(...)` call across all existing and new scripts must include:

   ```python
   device.connect(
       log_stdout=False,
       init_exec_commands=[],
       init_config_commands=[],
       learn_hostname=True,
   )
   ```

---

## 4. Development & Testing Workflow

### Running Local Tests in the Source Repository

Verify every change to a script or mock file using both offline tests prior to deployment:

```bash
# 1. Test NTP validator (expects exit code 1)
uv run python -W ignore scripts/validate_ntp_servers.py \
  --testbed assets/mock/testbed_mock.yaml \
  --device Mock-Router-1 \
  --servers 10.0.0.1 10.0.0.2

# 2. Test OSPF validator (expects exit code 1)
uv run python -W ignore scripts/validate_ospf_neighbors.py \
  --testbed assets/mock/testbed_mock.yaml \
  --device Mock-Router-1 \
  --neighbors 10.255.0.2 10.255.0.3
```

### Deploying to the Global OpenCode Skill Directory

Whenever a new script is added or an existing one is updated, sync the changes to `/Users/tom/.config/opencode/skills/network-config-validator/`:

1. Copy `scripts/` and `assets/mock/iosxe_mock_data.yaml` into the global skill directory.
2. Ensure the global `SKILL.md` uses `--project /Users/tom/.config/opencode/skills/network-config-validator` along with absolute script and mock file paths on all `uv run` commands.
3. If new Python dependencies were added, run `uv sync --project /Users/tom/.config/opencode/skills/network-config-validator`.

---

## 5. Checklist for Adding New Validation Modules

When asked to create a new validation module (e.g., `validate_bgp_neighbors.py`, `validate_interfaces.py`, `validate_vlans.py`):

1. Create a new CLI script in `scripts/` following the exact same `argparse` + JSON + exit-code (`0`/`1`/`2`) pattern.
2. Use the corresponding `device.learn("<feature>")` Ops model and guard access with `getattr(model, "info", {})`.
3. Add the required simulated `show` command outputs to `assets/mock/iosxe_mock_data.yaml`.
4. Update both the local `SKILL.md` and the global `SKILL.md` with usage instructions and a corresponding self-test step.
