"""Finds the two compiled libraries, or compiles them when they are missing or do not belong to the sources and flags (needs a C++17 compiler).

Results repeat to the last digit only with the flags below.  On x86-64 processors with AVX2 and FMA (since about 2013) they do not depend on
the machine.  Elsewhere the code runs just as well, but sums are rounded differently; a run is then the same up to rounding, except that now
and then a robot meets another one time step earlier or later.  EW_ONLINE_CXXFLAGS replaces the flags.
"""

import ctypes
import hashlib
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CPP = HERE / "cpp"
SOURCES = {
    "protocol": ("protocol_world.cpp", ("robot.hpp", "timetable.hpp", "whole_laps.hpp", "self_test.hpp", "messages.hpp", "mirror.hpp")),
    "simulator": ("simulator_api.cpp", ("simulator.hpp", "geometry.hpp", "rules.hpp", "role_based.hpp", "measure.hpp")),
}
RELAX = ["-fno-math-errno", "-fno-trapping-math", "-fno-signed-zeros"]


def flags(name):
    own = os.environ.get("EW_ONLINE_CXXFLAGS")
    if own is not None:
        return own.split()
    x86 = platform.machine().lower() in ("x86_64", "amd64")
    return ["-O3"] + (["-march=x86-64-v3"] if x86 else []) + (RELAX if name == "simulator" else [])


def command(name, target):
    compiler = os.environ.get("CXX") or shutil.which("g++") or shutil.which("clang++") or "c++"
    return [compiler, "-std=c++17", *flags(name), "-shared", "-fPIC", "-o", str(target), str(CPP / SOURCES[name][0])]


def file_name(name):
    """Contains a hash of the sources and flags, so that an outdated library is never loaded."""
    main, headers = SOURCES[name]
    content = b"".join((CPP / f).read_bytes() for f in (main, *headers)) + " ".join(flags(name)).encode()
    return f"lib{name}-{hashlib.sha256(content).hexdigest()[:12]}.so"


def build(name, folder=HERE):
    """Compile one library into `folder`; written under another name first, so that parallel processes cannot load half a file."""
    target = Path(folder) / file_name(name)
    handle, part = tempfile.mkstemp(suffix=".so", dir=folder)
    os.close(handle)
    try:
        subprocess.run(command(name, part), check=True)
        os.chmod(part, 0o755)
        for old in Path(folder).glob(f"lib{name}-*.so"):
            old.unlink()
        os.replace(part, target)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return target


def load(name):
    folders = [HERE, Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "expresswaves_online"]
    for folder in folders:
        if (folder / file_name(name)).exists():
            return ctypes.CDLL(str(folder / file_name(name)))
    folder = folders[0] if os.access(HERE, os.W_OK) else folders[1]
    folder.mkdir(parents=True, exist_ok=True)
    return ctypes.CDLL(str(build(name, folder)))
