import re
import sys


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


def main(arguments):
    if len(arguments) != 2:
        print("Usage: python3 active_device_scanner.py 192.168.56.0/24", file=sys.stderr)
        return 2
    try:
        network_prefix = get_network_prefix(arguments[1])
    except ValueError as error:
        print(f"Invalid input: {error}", file=sys.stderr)
        return 2
    print(f"Subnet accepted: {network_prefix}.0/24")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
