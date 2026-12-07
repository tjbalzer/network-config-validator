import argparse
import json
import sys
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

from genie.testbed import load


def validate_ospf(testbed_path: str, device_name: str, expected_neighbors: list):
    """Validates whether all expected OSPF neighbors are present and in FULL state."""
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
        ospf_model = device.learn("ospf")
        device.disconnect()

        # Safe access in case OSPF is not configured on the target device
        ospf_info = getattr(ospf_model, "info", {})
        vrfs = ospf_info.get("vrf", {})

        # Traverse the unified Genie OSPF Ops model across all VRFs and instances
        actual_neighbors = {}
        for vrf_data in vrfs.values():
            ipv4_af = vrf_data.get("address_family", {}).get("ipv4", {})
            for inst_data in ipv4_af.get("instance", {}).values():
                for area_data in inst_data.get("areas", {}).values():
                    for intf_data in area_data.get("interfaces", {}).values():
                        for nbr_id, details in intf_data.get(
                            "neighbors", {}
                        ).items():
                            actual_neighbors[nbr_id] = details.get(
                                "state", "UNKNOWN"
                            )

        missing = []
        not_full = []

        for expected_id in expected_neighbors:
            if expected_id not in actual_neighbors:
                missing.append(expected_id)
            elif not actual_neighbors[expected_id].upper().startswith("FULL"):
                not_full.append({
                    "neighbor_id": expected_id,
                    "current_state": actual_neighbors[expected_id],
                })

        is_compliant = len(missing) == 0 and len(not_full) == 0

        result = {
            "device": device_name,
            "os": device.os,
            "compliant": is_compliant,
            "active_neighbors": actual_neighbors,
            "missing_neighbors": missing,
            "degraded_neighbors": not_full,
        }
        print(json.dumps(result, indent=2))
        sys.exit(0 if is_compliant else 1)

    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Validate OSPF neighbors and FULL state via pyATS (IOS-XE, NX-OS, EOS)"
    )
    parser.add_argument(
        "--testbed", required=True, help="Path to the pyATS testbed.yaml file"
    )
    parser.add_argument(
        "--device", required=True, help="Target device name in the testbed"
    )
    parser.add_argument(
        "--neighbors",
        nargs="+",
        required=True,
        help="Expected OSPF neighbor Router IDs",
    )
    args = parser.parse_args()

    validate_ospf(args.testbed, args.device, args.neighbors)
