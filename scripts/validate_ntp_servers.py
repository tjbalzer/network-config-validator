import argparse
import json
import sys
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

from genie.testbed import load


def validate_ntp(testbed_path: str, device_name: str, expected_servers: list):
    """Validates whether all expected NTP servers are configured on a device."""
    try:
        testbed = load(testbed_path)
        device = testbed.devices[device_name]
        device.connect(
            log_stdout=False,
            init_exec_commands=[],
            init_config_commands=[],
            learn_hostname=True,
        )

        # Vendor-agnostic operational state learning (IOS-XE, NX-OS, Arista cEOS)
        ntp_model = device.learn("ntp")
        device.disconnect()

        # Traverse the Genie NTP Ops model across all VRFs: vrf -> associations -> address
        ntp_info = getattr(ntp_model, "info", {})
        configured_peers = []

        vrfs = ntp_info.get("vrf", {})
        for vrf_data in vrfs.values():
            addresses = vrf_data.get("associations", {}).get("address", {})
            configured_peers.extend(addresses.keys())

        missing = [
            srv for srv in expected_servers if srv not in configured_peers
        ]

        result = {
            "device": device_name,
            "os": device.os,
            "compliant": len(missing) == 0,
            "configured_servers": list(set(configured_peers)),
            "missing_servers": missing,
        }
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["compliant"] else 1)

    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Validate configured NTP servers via pyATS (IOS-XE, NX-OS, EOS)"
    )
    parser.add_argument(
        "--testbed", required=True, help="Path to the pyATS testbed.yaml file"
    )
    parser.add_argument(
        "--device", required=True, help="Target device name in the testbed"
    )
    parser.add_argument(
        "--servers",
        nargs="+",
        required=True,
        help="Expected NTP server IP addresses",
    )
    args = parser.parse_args()

    validate_ntp(args.testbed, args.device, args.servers)
