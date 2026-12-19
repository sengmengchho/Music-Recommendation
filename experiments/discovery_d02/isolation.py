"""Linux-only input verification and irreversible worker restrictions."""

import ctypes as c
import errno
import hashlib
import io
import os
from pathlib import Path
import stat


def restrict(*, decoding=False):
    """Synchronize restrictions across existing native threads. Fail on any error."""
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = c.c_void_p
    ctx = c.c_void_p(lib.seccomp_init(0x7fff0000))  # SCMP_ACT_ALLOW
    if not ctx:
        raise RuntimeError("seccomp unavailable")
    calls = "socket socketpair connect bind listen accept accept4 sendto sendmsg sendmmsg io_uring_setup io_uring_enter io_uring_register"
    if decoding:
        calls += (" open openat openat2 creat open_by_handle_at getdents getdents64"
                  " execve execveat fork vfork clone clone3 pidfd_getfd ptrace"
                  " rename renameat renameat2 unlink unlinkat link linkat symlink symlinkat"
                  " truncate mkdir mkdirat mount chdir")
    try:
        if lib.seccomp_attr_set(ctx, 4, 1):  # SCMP_FLTATR_CTL_TSYNC
            raise RuntimeError("Cannot synchronize filters")
        for call in calls.split():
            nr = lib.seccomp_syscall_resolve_name(call.encode())
            if nr < 0 or lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, nr, 0):
                raise RuntimeError(f"Cannot block {call}")
        if lib.seccomp_load(ctx):
            raise RuntimeError("Cannot load worker restrictions")
    finally:
        lib.seccomp_release(ctx)


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns, info.st_mtime_ns


def snapshot(root, pins, name, *, keep=True):
    """Verify a regular file and consume only the bytes hashed on its original descriptor."""
    if name not in pins or Path(name).is_absolute() or any(part in ("", ".", "..") for part in name.split("/")):
        raise PermissionError("Unlisted input")
    path = root / name
    if (path.suffix not in {".json", ".npz", ".npy", ".parquet"} or path.name.startswith("test")
            or path.name.startswith("phase06_test") or path.resolve(strict=True) != path):
        raise PermissionError("Redirected or forbidden input")
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW
    directory = os.open("/", flags | os.O_DIRECTORY)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        original = path.lstat()
        if (not stat.S_ISREG(original.st_mode) or original.st_nlink != 1
                or original.st_uid != os.getuid() or original.st_mode & 0o022):
            raise PermissionError("Unsafe input type or ownership")
        fd = os.open(path.name, flags | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            stamp = identity(original)
            if stamp != identity(os.fstat(fd)):
                raise PermissionError("Input identity changed")
            payload = stream.read() if keep else None
            observed = hashlib.sha256(payload) if keep else hashlib.file_digest(stream, "sha256")
            if (observed.hexdigest() != pins[name] or stamp != identity(os.fstat(fd))
                    or stamp != identity(path.lstat()) or path.resolve(strict=True) != path):
                raise PermissionError("Input identity or content changed")
            return payload
    finally:
        os.close(directory)


class Inputs:
    def __init__(self, root, pins, needed):
        if not set(needed) <= pins.keys():
            raise PermissionError("Unregistered input")
        self.data = {}
        for name in pins:
            payload = snapshot(root, pins, name, keep=name in needed)
            if payload is not None:
                self.data[name] = payload

    def take(self, name):
        return io.BytesIO(self.data.pop(name))
