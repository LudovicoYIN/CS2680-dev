"""Run one Python file inside the course's Linux task container without external connections or exec."""
import ctypes
import errno
from pathlib import Path
import resource
import runpy
import sys


def main():
    path = Path(sys.argv[1]).resolve(strict=True)
    if not path.is_relative_to(Path.cwd()) or path.suffix != ".py":
        raise ValueError("Choose a Python file in the current workspace")
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    ctx = lib.seccomp_init(0x7FFF0000)  # SCMP_ACT_ALLOW
    if not ctx:
        raise RuntimeError("Unable to initialize the syscall filter")
    try:
        deny = 0x00050000 | errno.EPERM  # SCMP_ACT_ERRNO
        for name in ("socket", "connect", "execve", "execveat", "ptrace", "unshare", "setns"):
            number = lib.seccomp_syscall_resolve_name(name.encode())
            if number >= 0 and lib.seccomp_rule_add(ctx, deny, number, 0) != 0:
                raise RuntimeError("Could not restrict " + name)
        if lib.seccomp_load(ctx) != 0:
            raise RuntimeError("Could not load the syscall filter")
    finally:
        lib.seccomp_release(ctx)
    resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
    sys.path.insert(0, str(path.parent))
    sys.argv = [str(path)]
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    main()
