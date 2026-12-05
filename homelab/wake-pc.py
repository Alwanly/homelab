#!/usr/bin/env python3
"""Send a Wake-on-LAN magic packet from the Raspberry Pi."""

import argparse
import re
import socket


def mac_address(value):
    if not re.fullmatch(r"[0-9a-fA-F]{2}([:-])[0-9a-fA-F]{2}(?:\1[0-9a-fA-F]{2}){4}", value):
        raise argparse.ArgumentTypeError("MAC address must look like AA:BB:CC:DD:EE:FF")
    return bytes.fromhex(value.replace(":", "").replace("-", ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mac", type=mac_address, help="QWER-PC's wired network adapter MAC address")
    parser.add_argument("--broadcast", default="255.255.255.255", help="LAN broadcast IPv4 address")
    args = parser.parse_args()

    packet = b"\xff" * 6 + args.mac * 16
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.sendto(packet, (args.broadcast, 9))
    except OSError as exc:
        parser.exit(1, f"Could not send Wake-on-LAN packet: {exc}\n")
    print("Wake-on-LAN packet sent; this does not confirm that QWER-PC started.")


if __name__ == "__main__":
    main()
