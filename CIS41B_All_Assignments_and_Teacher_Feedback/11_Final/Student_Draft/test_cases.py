"""Run after starting server.py: python test_cases.py. Uses the real TCP server."""

from database import get_action_for_opcode
from client import RobotClient


def main():
    client = RobotClient()
    second_client = RobotClient()
    try:
        try:
            client.send_command("010")
        except ConnectionError:
            print("PASS: a disconnected client cannot send")
        else:
            raise AssertionError("Disconnected send should fail")

        assert get_action_for_opcode("010") == "Move Forward"
        assert get_action_for_opcode("999") is None
        print("PASS: database returns an action or None")

        print(client.connect("127.0.0.1", 5000))
        cases = [
            ("000", "Robot stopping"),
            ("001", "Robot powering on"),
            ("010", "Robot moving forward"),
            ("011", "Robot moving backward"),
            ("100", "Robot turning left"),
            ("101", "Robot turning right"),
            ("110", "Robot raising arm"),
            ("111", "Robot lowering arm"),
            ("999", "Invalid command"),
            ("01", "Invalid command"),
            ("0100", "Invalid command"),
            ("0a0", "Invalid command"),
            ("010 ", "Invalid command"),
        ]
        for opcode, expected in cases:
            actual = client.send_command(opcode)
            assert actual == expected, f"{opcode!r}: expected {expected!r}, got {actual!r}"
            print(f"PASS: {opcode!r} -> {actual}")

        # Leave the first client connected while another connects and sends.
        second_client.connect("127.0.0.1", 5000)
        assert second_client.send_command("110") == "Robot raising arm"
        assert client.send_command("111") == "Robot lowering arm"
        print("PASS: two connected clients both receive responses")
        second_client.close()
        assert client.send_command("000") == "Robot stopping"
        print("PASS: one client's disconnect does not stop the other")
    finally:
        client.close()
        second_client.close()
    print("All automated test cases passed.")


if __name__ == "__main__":
    main()
