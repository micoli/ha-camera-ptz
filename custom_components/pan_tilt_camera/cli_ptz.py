#!/usr/bin/env python3
"""PTZ CLI for IPC360 PC540 (Puwell firmware, ccddeeff binary protocol)."""

import argparse
import asyncio
import importlib.util
import os
import sys
import time

# Load ptz_tcp_ipc360.py without triggering its relative imports by injecting a stub package.
_pkg = "pan_tilt_camera"
_pkg_dir = os.path.dirname(__file__)
if _pkg not in sys.modules:
    import types
    _stub = types.ModuleType(_pkg)
    _stub.__path__ = [_pkg_dir]
    _stub.__package__ = _pkg
    sys.modules[_pkg] = _stub
    # stub out .const so ptz_tcp_ipc360.py's relative import resolves
    _const = types.ModuleType(f"{_pkg}.const")
    _const.CAMERA_PORTS = [23456, 34567]
    _const.TCP_TIMEOUT  = 2.0
    sys.modules[f"{_pkg}.const"] = _const

_spec = importlib.util.spec_from_file_location(
    f"{_pkg}.ptz", os.path.join(_pkg_dir, "ptz_tcp_ipc360.py"),
)
_ptz_mod = importlib.util.module_from_spec(_spec)
_ptz_mod.__package__ = _pkg
sys.modules[f"{_pkg}.ptz"] = _ptz_mod
_spec.loader.exec_module(_ptz_mod)
send_ptz    = _ptz_mod.send_ptz
build_packet = _ptz_mod.build_packet

CAMERA_PORTS     = sys.modules[f"{_pkg}.const"].CAMERA_PORTS
DEFAULT_SPEED    = 10
DEFAULT_DURATION = 0.5


def _send(camera_ip: str, token: bytes, pan: int = 0, tilt: int = 0, zoom: int = 0):
    asyncio.run(send_ptz(camera_ip, token, pan, tilt, zoom))


def move(camera_ip: str, token: bytes, direction: str, speed: int = DEFAULT_SPEED):
    vectors = {
        "left":    (-speed,      0,      0),
        "right":   ( speed,      0,      0),
        "up":      (     0,  speed,      0),
        "down":    (     0, -speed,      0),
        "zoomin":  (     0,      0,  speed),
        "zoomout": (     0,      0, -speed),
    }
    pan, tilt, zoom = vectors[direction]
    _send(camera_ip, token, pan, tilt, zoom)


def stop(camera_ip: str, token: bytes):
    _send(camera_ip, token)


# ── Interactive mode ─────────────────────────────────────────────────────────

def interactive(camera_ip: str, token: bytes, speed: int = DEFAULT_SPEED):
    import tty, termios

    print("Interactive PTZ — IPC360 PC540")
    print("  Arrow keys : pan/tilt     z/x : zoom in/out")
    print("  s : stop                  q   : quit")
    print()

    fd  = sys.stdin.fileno()
    old = termios.tcgetattr(fd)

    def read_key():
        ch = sys.stdin.read(1)
        if ch == '\x1b':
            ch2 = sys.stdin.read(1)
            if ch2 == '[':
                return '\x1b[' + sys.stdin.read(1)
        return ch

    key_map = {
        '\x1b[D': "left",
        '\x1b[C': "right",
        '\x1b[A': "up",
        '\x1b[B': "down",
        'z':      "zoomin",
        'x':      "zoomout",
    }

    try:
        tty.setraw(fd)
        while True:
            key = read_key()
            if key == 'q':
                stop(camera_ip, token)
                break
            elif key == 's':
                stop(camera_ip, token)
                print("\r[stopped]  ", end="", flush=True)
            elif key in key_map:
                move(camera_ip, token, key_map[key], speed)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        stop(camera_ip, token)
        print()


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="PTZ CLI — IPC360 PC540 / Puwell",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --camera 192.168.1.100 --token a26fd13f65c32b91 move left
  %(prog)s --camera 192.168.1.100 --token a26fd13f65c32b91 move right --speed 50 --duration 1.0
  %(prog)s --camera 192.168.1.100 --token a26fd13f65c32b91 zoom in
  %(prog)s --camera 192.168.1.100 --token a26fd13f65c32b91 stop
  %(prog)s --camera 192.168.1.100 --token a26fd13f65c32b91 interactive
""")
    parser.add_argument("--camera", required=True, metavar="IP",    help="Camera IP address")
    parser.add_argument("--token",  required=True, metavar="HEX",   help="Session token (16 hex chars)")

    sub = parser.add_subparsers(dest="cmd", required=True)

    pm = sub.add_parser("move", help="Move camera")
    pm.add_argument("direction", choices=["left", "right", "up", "down"])
    pm.add_argument("--speed",    type=int,   default=DEFAULT_SPEED, metavar="1-100")
    pm.add_argument("--duration", type=float, default=DEFAULT_DURATION,
                    help="seconds (0 = continuous until 'stop')")

    pz = sub.add_parser("zoom", help="Zoom in or out")
    pz.add_argument("direction", choices=["in", "out"])
    pz.add_argument("--speed",    type=int,   default=DEFAULT_SPEED)
    pz.add_argument("--duration", type=float, default=DEFAULT_DURATION)

    sub.add_parser("stop",        help="Stop movement")
    pi = sub.add_parser("interactive", help="Keyboard control (arrow keys)")
    pi.add_argument("--speed", type=int, default=DEFAULT_SPEED, metavar="1-100")

    args = parser.parse_args()

    try:
        token = bytes.fromhex(args.token)
        if len(token) != 8:
            raise ValueError("token must be exactly 16 hex characters (8 bytes)")
    except ValueError as e:
        print(f"error: --token: {e}", file=sys.stderr)
        sys.exit(1)

    camera_ip = args.camera

    try:
        if args.cmd == "move":
            move(camera_ip, token, args.direction, args.speed)
            if args.duration > 0:
                time.sleep(args.duration)
                stop(camera_ip, token)
            print(f"Moved {args.direction} for {args.duration}s at speed {args.speed}")

        elif args.cmd == "zoom":
            d = "zoomin" if args.direction == "in" else "zoomout"
            move(camera_ip, token, d, args.speed)
            if args.duration > 0:
                time.sleep(args.duration)
                stop(camera_ip, token)
            print(f"Zoomed {args.direction} for {args.duration}s")

        elif args.cmd == "stop":
            stop(camera_ip, token)
            print("Stopped")

        elif args.cmd == "interactive":
            interactive(camera_ip, token, args.speed)

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
