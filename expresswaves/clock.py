"""The clock of all time budgets: wall time, or processor time if EXPRESSWAVES_CLOCK=processor, so that a plan does not depend on
what else a busy machine is doing.  Processor time is counted per thread at work: two threads side by side for a second make a second."""
from contextlib import contextmanager
import os
import time

PROCESSOR = os.environ.get("EXPRESSWAVES_CLOCK", "wall") == "processor"
_base, _mark, _threads = 0.0, 0.0, 1


def now():
    return _base + (time.process_time() - _mark) / _threads if PROCESSOR else time.time()


def _count(threads):
    global _base, _mark, _threads
    _base, _mark, _threads = now(), time.process_time(), threads


@contextmanager
def side_by_side(threads):
    """From here on `threads` threads are at work."""
    if PROCESSOR:
        _count(threads)
    try:
        yield
    finally:
        if PROCESSOR:
            _count(1)
