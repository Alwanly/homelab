import importlib.util
import pathlib
import socket
import subprocess
import sys
import unittest
from unittest import mock


SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "wake-pc.py"
SPEC = importlib.util.spec_from_file_location("wake_pc", SCRIPT)
wake_pc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wake_pc)


class WakePcTests(unittest.TestCase):
    def test_valid_mac_formats(self):
        expected = bytes.fromhex("aabbccddeeff")
        self.assertEqual(wake_pc.mac_address("AA:BB:CC:DD:EE:FF"), expected)
        self.assertEqual(wake_pc.mac_address("aa-bb-cc-dd-ee-ff"), expected)

    def test_invalid_mac_exits_without_sending(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "aa:bb-cc:dd:ee:ff"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("MAC address must look like", result.stderr)

    @mock.patch.object(wake_pc.socket, "socket")
    @mock.patch.object(sys, "argv", ["wake-pc.py", "01:23:45:67:89:ab", "--broadcast", "192.168.1.255"])
    def test_sends_magic_packet_to_requested_address(self, create_socket):
        wake_pc.main()
        sock = create_socket.return_value.__enter__.return_value
        sock.setsockopt.assert_called_once_with(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto.assert_called_once_with(
            b"\xff" * 6 + bytes.fromhex("0123456789ab") * 16, ("192.168.1.255", 9)
        )

    @mock.patch.object(wake_pc.socket, "socket")
    @mock.patch.object(sys, "argv", ["wake-pc.py", "01:23:45:67:89:ab"])
    def test_reports_socket_error(self, create_socket):
        create_socket.side_effect = OSError("network unavailable")
        with self.assertRaises(SystemExit) as result:
            wake_pc.main()
        self.assertEqual(result.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
