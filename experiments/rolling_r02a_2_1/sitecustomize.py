"""Interpreter startup sentinel inside the mount, PID and network namespaces."""
import os
import sys

def verify():
    import errno
    import socket
    from pathlib import Path
    if sys.version_info[:3] != (3, 12, 9) or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError("interpreter")
    if Path("/proc/self/status").read_text().split("CapEff:")[1].split()[0].strip("0"):
        raise RuntimeError("capabilities")
    denied = Path(Path("/denied").read_text().strip())
    for attempt in (lambda: os.listdir(denied), lambda: (denied/"artificial.parquet").read_bytes(),
                    lambda: Path("/unrelated-project").read_bytes()):
        try:
            attempt()
        except FileNotFoundError:
            continue
        raise RuntimeError("unexpected visibility")
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        try:
            socket.socket(family)
        except PermissionError as exc:
            if exc.errno == errno.EPERM:
                continue
        raise RuntimeError("socket")
    if (Path("/var/tmp").stat().st_mode & 0o777) != 0o700:
        raise RuntimeError("scratch")
    return True

try:
    ready = verify()
    sys.path.append("/deps")
except BaseException:
    os.write(2, b"startup isolation failed\n")
    os._exit(78)
