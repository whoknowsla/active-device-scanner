# Active Device Scanner

A small Python 3 command-line program that checks which devices in a private /24 network are reachable. It sends one ICMP echo request to each of the 254 usable addresses and saves the addresses that answer to a JSON file.

This is project 3 for the BGT 217 Cyber Attack and Defense Methods course at OSTIM Technical University.

## Requirements

- Linux, for example Kali Linux
- Python 3.7 or newer
- The `ping` and `ip` commands (packages `iputils-ping` and `iproute2` on Kali)

No external Python packages are needed.

## Installation and usage

```bash
git clone https://github.com/whoknowsla/active-device-scanner.git
cd active-device-scanner
python3 active_device_scanner.py 192.168.56.0/24
```

Replace `192.168.56.0/24` with your own authorized subnet. Results are saved to `active_devices_04.json` in the current folder. An existing file with that name is replaced.

Press Ctrl+C to stop. A stopped scan does not save a file.

Exit codes: `0` success, `1` runtime error, `2` invalid input, `130` stopped by the user.

## Example JSON output

These addresses are an illustration, not real scan results.

```json
[
    "192.168.56.1",
    "192.168.56.101",
    "192.168.56.102"
]
```

If no device answers, the file contains an empty array: `[]`.

## Tests

The tests use simulated replies and send no network traffic.

```bash
python3 test_active_device_scanner.py
```

## Limitations

- A device that blocks ICMP does not appear in the results, even if it is online.
- Addresses are checked one by one with a one-second wait, so a scan can take about four minutes.
- Only private IPv4 /24 subnets that are directly connected to this computer are accepted.
- The program cannot tell who owns a network or whether it is isolated. The user must check this.

## Authorized use

This program is for education. Use it only on an isolated laboratory network, such as a VirtualBox Host-Only network, or on a network that you own. Do not use it on networks without permission.

## Author

Deniz Aygün
