import sys

import active_device_scanner as scanner


def is_rejected(subnet):
    try:
        scanner.get_network_prefix(subnet)
    except ValueError:
        return True
    return False


def test_private_subnets_return_their_prefix():
    assert scanner.get_network_prefix("192.168.56.0/24") == "192.168.56"
    assert scanner.get_network_prefix("10.0.4.0/24") == "10.0.4"
    assert scanner.get_network_prefix("172.16.4.0/24") == "172.16.4"
    assert scanner.get_network_prefix("172.31.4.0/24") == "172.31.4"


def test_wrongly_written_subnets_are_rejected():
    for subnet in ["", "hello", "192.168.56.0", "192.168.56.5/24", "192.168.0.0/16", "192.168.56.0/24; ls", "192.168.56.0/24\n"]:
        assert is_rejected(subnet), subnet


def test_numbers_above_255_are_rejected():
    assert is_rejected("192.168.256.0/24")
    assert is_rejected("10.999.1.0/24")


def test_public_subnets_are_rejected():
    for subnet in ["8.8.8.0/24", "172.15.4.0/24", "172.32.4.0/24", "192.169.1.0/24"]:
        assert is_rejected(subnet), subnet


def test_main_returns_2_for_wrong_input():
    assert scanner.main(["active_device_scanner.py"]) == 2
    assert scanner.main(["active_device_scanner.py", "8.8.8.0/24"]) == 2
    assert scanner.main(["active_device_scanner.py", "192.168.56.0/24", "extra"]) == 2


def run_tests():
    failed_tests = 0
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            try:
                test()
                print(f"PASS {name}")
            except Exception as error:
                failed_tests += 1
                print(f"FAIL {name}: {type(error).__name__} {error}")
    return 1 if failed_tests else 0


if __name__ == "__main__":
    sys.exit(run_tests())
