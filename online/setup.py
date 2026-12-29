"""Compiles the two C++ libraries during installation.  Without a compiler the installation still works and the package compiles on first use."""

import importlib.util
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py
from setuptools.dist import Distribution

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("native", HERE / "expresswaves_online" / "_native.py")
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)


class Build(build_py):
    def run(self):
        super().run()
        folder = HERE / "expresswaves_online" if getattr(self, "editable_mode", False) else Path(self.build_lib) / "expresswaves_online"
        for name in native.SOURCES:
            try:
                native.build(name, folder)
            except Exception as e:
                print(f"{name} not compiled ({e}); this will be tried again on first use")


class Binary(Distribution):  # the wheel is not portable
    def has_ext_modules(self):
        return True


setup(cmdclass=dict(build_py=Build), distclass=Binary)
