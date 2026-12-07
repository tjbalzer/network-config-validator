# Network Configuration Validator (AI Agent Skill)

A deterministic **Network Configuration & Operational State Validator** built on **Cisco pyATS / Genie**, implemented according to the open **Agent Skills Standard (`SKILL.md`)**.

This skill enables AI coding agents (such as **OpenCode**, **Claude Code**, **Cursor**, or **GitHub Copilot**) to query live network device states and receive structured JSON output without guessing CLI commands or parsing unstructured text.

---

## Supported Platforms

By leveraging vendor-agnostic Genie Ops models (`device.learn(...)`), the validation scripts work across multiple network operating systems without code changes:

* **Cisco IOS-XE** (`os: iosxe`)
* **Cisco NX-OS** (`os: nxos`)
* **Arista EOS / cEOS** (`os: eos`)

---

## Project Structure

```text
network-config-validator/
├── AGENTS.md                         # Development context for OpenCode
├── SKILL.md                          # Agent instructions, exit codes & self-test
├── README.md                         # Project documentation
├── pyproject.toml                    # uv / Python dependencies (pyats[full], setuptools)
├── uv.lock                           # Lockfile for reproducible environments
├── scripts/
│   ├── validate_ntp_servers.py       # Validates configured NTP peers across all VRFs
│   └── validate_ospf_neighbors.py    # Validates OSPF neighbors & FULL adjacency states
└── assets/
    └── mock/
        ├── testbed_mock.yaml         # Offline testbed (Unicon mock_device_cli)
        └── iosxe_mock_data.yaml      # Simulated CLI outputs for NTP & OSPF
```

---

## Installation & Setup

This project uses **[uv](https://astral.sh)** to manage an isolated Python 3.12 environment.

```bash
# 1. Install dependencies (automatically creates .venv)
uv sync

# 2. Verify installation
uv run python -W ignore -c "import genie.testbed, unicon; print('OK: pyATS & Genie ready')"
```

---

## OpenCode Integration (Global Skill)

To make the skill available across all projects in **OpenCode**, copy the directory into the global OpenCode skills folder:

```bash
mkdir -p ~/.config/opencode/skills/
cp -R . ~/.config/opencode/skills/network-config-validator
```

*Note:* Update `--mock_data_dir` in `~/.config/opencode/skills/network-config-validator/assets/mock/testbed_mock.yaml` to the full absolute path (`/Users/<YOUR_USER>/.config/opencode/skills/network-config-validator/assets/mock`) so the offline self-test works from any working directory.

---

## Live Usage (Production / Lab)

### 1. Export Credentials as Environment Variables

The `testbed.yaml` uses pyATS `%ENV{...}` syntax so no plaintext passwords are stored in the repository:

```bash
export PYATS_USERNAME="netops_readonly"
export PYATS_PASSWORD="YourPassword"
export PYATS_ENABLE_PASSWORD="YourEnablePassword"
```

### 2. Example `testbed.yaml` (in your working directory)

```yaml
testbed:
  name: Lab-Network
  credentials:
    default:
      username: "%ENV{PYATS_USERNAME}"
      password: "%ENV{PYATS_PASSWORD}"
    enable:
      password: "%ENV{PYATS_ENABLE_PASSWORD}"

devices:
  Cisco-IOSXE-1:
    os: iosxe
    type: router
    connections:
      cli:
        protocol: ssh
        ip: 172.20.20.11
        port: 22
        arguments:
          connection_timeout: 10
          ssh_options: "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"

  Arista-cEOS-1:
    os: eos
    type: switch
    connections:
      cli:
        protocol: ssh
        ip: 172.20.20.13
        port: 22
        arguments:
          connection_timeout: 10
          ssh_options: "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"
```

---

## Direct CLI Usage & Exit Codes

Both scripts emit structured JSON to `stdout` and communicate validation results via standard exit codes:

* **Exit Code `0` (`"compliant": true`):** All expected requirements are met.
* **Exit Code `1` (`"compliant": false`):** Deviation detected (details provided in JSON).
* **Exit Code `2` (`"error"`):** Connection, authentication, or parsing failure.

### Validate NTP Servers

```bash
uv run python -W ignore scripts/validate_ntp_servers.py \
  --testbed testbed.yaml \
  --device Arista-cEOS-1 \
  --servers 10.0.0.1 10.0.0.2
```

### Validate OSPF Neighbors

```bash
uv run python -W ignore scripts/validate_ospf_neighbors.py \
  --testbed testbed.yaml \
  --device Cisco-IOSXE-1 \
  --neighbors 10.255.0.2 10.255.0.3
```

---

## Offline Self-Test (No Network Hardware Required)

Using Unicon `mock_device_cli`, both validators can be tested completely offline without real network devices:

```bash
# NTP Self-Test (expects exit code 1: 10.0.0.1 active, 10.0.0.2 missing)
uv run python -W ignore scripts/validate_ntp_servers.py \
  --testbed assets/mock/testbed_mock.yaml \
  --device Mock-Router-1 \
  --servers 10.0.0.1 10.0.0.2

# OSPF Self-Test (expects exit code 1: 10.255.0.2=full, 10.255.0.3=exstart)
uv run python -W ignore scripts/validate_ospf_neighbors.py \
  --testbed assets/mock/testbed_mock.yaml \
  --device Mock-Router-1 \
  --neighbors 10.255.0.2 10.255.0.3
```

---

## Security Principles

* **Strict Read-Only Operation:** Both scripts pass `init_exec_commands=[]` and `init_config_commands=[]` during connection setup, ensuring they never attempt to enter configuration mode (`configure terminal`).
* **Zero Credential Exposure:** Passwords are resolved strictly at runtime via environment variables.
