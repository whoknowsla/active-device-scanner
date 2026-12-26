import json
import os
import subprocess
import sys

import active_device_scanner as scanner

SIMULATED_PREFIX = "192.168.56"
SIMULATED_ACTIVE_HOSTS = [4, 104, 204]
SIMULATED_OUTPUT_FILE = "simulated_devices_04.json"
CONNECTED_ROUTE = "192.168.56.0/24 dev vboxnet0 proto kernel scope link src 192.168.56.1\n"
DISCONNECTED_ROUTE = "192.168.56.0/24 dev vboxnet0 proto kernel scope link src 192.168.56.1 linkdown\n"
ROUTER_ROUTE = "192.168.56.0/24 via 10.0.2.2 dev eth0\n"


def simulate_command(return_code, output="", error_output=""):
    sent_commands = []

    def simulated_run(command, **options):
        sent_commands.append(command)
        return subprocess.CompletedProcess(command, return_code, output, error_output)

    subprocess.run = simulated_run
    return sent_commands


def simulate_network(route_output=CONNECTED_ROUTE):
    sent_commands = []

    def simulated_run(command, **options):
        sent_commands.append(command)
        if command[0] == "ip":
            return subprocess.CompletedProcess(command, 0, route_output, "")
        host_number = int(command[-1].split(".")[3])
        return_code = 0 if host_number in SIMULATED_ACTIVE_HOSTS else 1
        return subprocess.CompletedProcess(command, return_code, "", "")

    subprocess.run = simulated_run
    return sent_commands


def simulate_failure(error):
    def simulated_run(command, **options):
        raise error

    subprocess.run = simulated_run


def error_message(function, *arguments):
    try:
        function(*arguments)
    except RuntimeError as error:
        return str(error)
    return None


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


def test_connected_subnet_is_accepted():
    simulate_command(0, CONNECTED_ROUTE)
    assert error_message(scanner.check_direct_connection, SIMULATED_PREFIX) is None


def test_subnets_that_are_not_directly_connected_are_refused():
    for route_output in ["", DISCONNECTED_ROUTE, ROUTER_ROUTE]:
        simulate_command(0, route_output)
        message = error_message(scanner.check_direct_connection, SIMULATED_PREFIX)
        assert message is not None and "not directly connected" in message, route_output


def test_failed_route_command_is_reported():
    simulate_command(1, "", "simulated ip error")
    assert "simulated ip error" in error_message(scanner.check_direct_connection, SIMULATED_PREFIX)


def test_missing_command_is_reported():
    simulate_failure(FileNotFoundError(2, "No such file or directory"))
    assert error_message(scanner.run_command, ["ping"]) == "Cannot run ping: No such file or directory"


def test_ping_return_codes():
    simulate_command(0)
    assert scanner.is_device_active("192.168.56.4") is True
    simulate_command(1)
    assert scanner.is_device_active("192.168.56.5") is False
    simulate_command(2, "", "simulated ping error")
    assert "simulated ping error" in error_message(scanner.is_device_active, "192.168.56.6")


def test_each_usable_address_gets_one_ping():
    sent_commands = simulate_network()
    scanner.find_active_devices(SIMULATED_PREFIX)
    pinged_addresses = [command[-1] for command in sent_commands]
    assert pinged_addresses == [f"192.168.56.{number}" for number in range(1, 255)]
    for command in sent_commands:
        assert command[0] == "ping"
        assert command[command.index("-c") + 1] == "1"


def test_active_devices_are_found_in_numeric_order():
    simulate_network()
    assert scanner.find_active_devices(SIMULATED_PREFIX) == ["192.168.56.4", "192.168.56.104", "192.168.56.204"]


def test_main_sends_no_ping_when_subnet_is_not_connected():
    sent_commands = simulate_network(route_output="")
    assert scanner.main(["active_device_scanner.py", "192.168.56.0/24"]) == 1
    assert [command[0] for command in sent_commands] == ["ip"]


def test_main_returns_130_after_keyboard_interruption():
    simulate_failure(KeyboardInterrupt())
    assert scanner.main(["active_device_scanner.py", "192.168.56.0/24"]) == 130


def read_and_delete(file_name):
    with open(file_name) as json_file:
        content = json_file.read()
    os.remove(file_name)
    return content


def test_results_are_saved_as_a_simple_json_array():
    scanner.save_results(["192.168.56.4", "192.168.56.104"], SIMULATED_OUTPUT_FILE)
    assert read_and_delete(SIMULATED_OUTPUT_FILE) == '[\n    "192.168.56.4",\n    "192.168.56.104"\n]\n'


def test_no_active_devices_gives_an_empty_json_array():
    scanner.save_results([], SIMULATED_OUTPUT_FILE)
    assert json.loads(read_and_delete(SIMULATED_OUTPUT_FILE)) == []


def test_file_writing_error_is_reported():
    message = error_message(scanner.save_results, [], "missing_folder/simulated_devices_04.json")
    assert message == "Cannot write missing_folder/simulated_devices_04.json: No such file or directory"


def test_main_saves_only_active_devices():
    simulate_network()
    scanner.OUTPUT_FILE = SIMULATED_OUTPUT_FILE
    assert scanner.main(["active_device_scanner.py", "192.168.56.0/24"]) == 0
    saved_devices = json.loads(read_and_delete(SIMULATED_OUTPUT_FILE))
    assert saved_devices == ["192.168.56.4", "192.168.56.104", "192.168.56.204"]


def run_tests():
    failed_tests = 0
    print("Simulated test data only. No real ping is sent.")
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
