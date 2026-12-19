"""Interpreter startup sentinel inside the mount, PID and network namespaces."""
import os
import sys

def check_fds():
    import ctypes
    import fcntl
    import stat
    from pathlib import Path

    # Linux x86-64 getdents64, with a known inventory descriptor. No transient
    # listdir descriptor to guess or ignore. An incomplete scan is fatal.
    fd = os.open("/proc/self/fd", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    entries = set()
    try:
        buf = ctypes.create_string_buffer(8192)
        syscall = ctypes.CDLL(None).syscall
        while True:
            count = syscall(217, fd, buf, len(buf))
            if count < 0:
                raise RuntimeError("descriptor scan")
            if not count:
                break
            pos = 0
            while pos < count:
                size = int.from_bytes(buf[pos+16:pos+18], "little")
                if size < 21 or pos+size > count:
                    raise RuntimeError("descriptor record")
                name = buf[pos+19:pos+size].split(b"\0", 1)[0]
                if name not in (b".", b".."):
                    entries.add(int(name))
                pos += size
        entries.remove(fd)
    finally:
        os.close(fd)
    expected = {0, 1, 2}
    worker = sys.argv[0] == "/project/experiments/rolling_r02a/worker.py"
    if worker:
        _, stage, grant, number, digest = sys.argv
        data = int(number)
        if data < 3 or stage not in ("route", "train", "validation", "evaluation", "stress"):
            raise RuntimeError("worker descriptor")
        info = os.fstat(data)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 0
                or not 0 < info.st_size <= 4 << 20
                or os.readlink(f"/proc/self/fd/{data}") != "/memfd:synthetic (deleted)"
                or fcntl.fcntl(data, 1034) & 15 != 15):
            raise RuntimeError("unsealed")
        # Worker verifies payload SHA-256 under its additional decoding restrictions.
        os.set_inheritable(data, False)
        expected.add(data)
    if entries != expected:
        for number in entries - expected:
            os.close(number)
        raise RuntimeError("unexpected descriptor")
    for number in (0, 1, 2):
        target = os.readlink(f"/proc/self/fd/{number}")
        if target != "/dev/null" and not stat.S_ISFIFO(os.fstat(number).st_mode):
            raise RuntimeError("stdio")
    return tuple(sorted(entries))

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
    inventory = check_fds()
    ready = verify()
    sys.path.append("/deps")
except BaseException:
    os.write(2, b"startup isolation failed\n")
    os._exit(78)

# Read-only observation of the original case completion points. This does not
# replace any runner function. Durations are intervals, including intervening setup.
if sys.argv[0] == "/project/experiments/rolling_r02a/runner.py":
    import time
    import atexit
    import json
    intervals = []
    mon = sys.monitoring

    def completed(code, offset, result):
        global previous
        now = time.monotonic_ns()
        intervals.append((sys._getframe(1).f_locals["name"], now - previous))
        previous = now

    def install(frame, event, arg):
        global previous
        if (event == "call" and frame.f_code.co_name == "main"
                and frame.f_code.co_filename == sys.argv[0]):
            sys.setprofile(None)
            mon.use_tool_id(4, "case_observer")
            mon.register_callback(4, mon.events.PY_RETURN, completed)
            for fn in ("ok", "expect"):
                mon.set_local_events(4, frame.f_globals[fn].__code__, mon.events.PY_RETURN)
            previous = time.monotonic_ns()

    @atexit.register
    def emit():
        print("INTERVALS", json.dumps(intervals), flush=True)
    sys.setprofile(install)
