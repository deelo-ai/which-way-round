"""Builds the C++ core as a plain shared library next to the package.  Without a compiler the install still works
(the package then tries to compile on first use and otherwise runs without the optimiser)."""
import os
import platform
from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext
from setuptools.command.build_py import build_py


FLAGS = ["-O3", "-std=c++17"] + (["-msse4.2"] if platform.machine() in ("x86_64", "AMD64") else [])


class PlainLibrary(build_ext):
    def get_export_symbols(self, ext):
        return ["ew_stale", "ew_phases", "ew_processor_clock", "ew_tree_dp", "ew_anneal", "ew_clockwork"]


class WithSource(build_py):
    """Puts core.cpp next to the modules, so that an install made without a compiler can still build it later."""

    def run(self):
        super().run()
        self.copy_file("cpp/core.cpp", os.path.join(self.build_lib, "expresswaves", "core.cpp"))


setup(ext_modules=[Extension("expresswaves._core", ["cpp/core.cpp"], language="c++", extra_compile_args=FLAGS, optional=True)],
      cmdclass=dict(build_ext=PlainLibrary, build_py=WithSource))
