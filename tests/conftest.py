"""Settings for all tests of the planner: two search threads, unless EXPRESSWAVES_THREADS says otherwise."""
import os

os.environ.setdefault("EXPRESSWAVES_THREADS", "2")
