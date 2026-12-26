import json
import re
import subprocess
import sys

OUTPUT_FILE = "active_devices_04.json"


def get_network_prefix(subnet):
    match = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.0/24", subnet)
    if match is None:
        raise ValueError("Write the subnet like this: 192.168.56.0/24")
    first = int(match.group(1))
    second = int(match.group(2))
    third = int(match.group(3))
    if first > 255 or second > 255 or third > 255:
        raise ValueError("Subnet numbers must be between 0 and 255.")
    is_private_10 = first == 10
    is_private_172 = first == 172 and 16 <= second <= 31
    is_private_192 = first == 192 and second == 168
    if not (is_private_10 or is_private_172 or is_private_192):
        raise ValueError("Only private subnets are allowed.")
    return f"{first}.{second}.{third}"


def run_command(command):
    try:
        return subprocess.run(command, capture_output=True, text=True)
    except OSError as error:
        raise RuntimeError(f"Cannot run {command[0]}: {error.strerror}")


def check_direct_connection(network_prefix):
    subnet = f"{network_prefix}.0/24"
    result = run_command(["ip", "-4", "route", "show", subnet])
    if result.returncode != 0:
        raise RuntimeError(f"Cannot read network routes: {result.stderr.strip()}")
    if "scope link" not in result.stdout or "linkdown" in result.stdout:
        raise RuntimeError(f"This computer is not directly connected to {subnet}")


def is_device_active(address):
    result = run_command(["ping", "-n", "-c", "1", "-W", "1", address])
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    raise RuntimeError(f"Ping failed for {address}: {result.stderr.strip()}")


def find_active_devices(network_prefix):
    active_devices = []
    for host_number in range(1, 255):
        address = f"{network_prefix}.{host_number}"
        if is_device_active(address):
            print(f"Active device: {address}")
            active_devices.append(address)
    return active_devices


def save_results(active_devices, file_name):
    try:
        with open(file_name, "w") as output_file:
            json.dump(active_devices, output_file, indent=4)
            output_file.write("\n")
    except OSError as error:
        raise RuntimeError(f"Cannot write {file_name}: {error.strerror}")


def main(arguments):
    if len(arguments) != 2:
        print("Usage: python3 active_device_scanner.py 192.168.56.0/24", file=sys.stderr)
        return 2
    try:
        network_prefix = get_network_prefix(arguments[1])
        check_direct_connection(network_prefix)
        print(f"Checking 254 addresses in {network_prefix}.0/24. This can take about 4 minutes.")
        active_devices = find_active_devices(network_prefix)
        save_results(active_devices, OUTPUT_FILE)
    except ValueError as error:
        print(f"Invalid input: {error}", file=sys.stderr)
        return 2
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Stopped by the user.", file=sys.stderr)
        return 130
    print(f"Active devices found: {len(active_devices)}")
    print(f"Results saved to {OUTPUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
