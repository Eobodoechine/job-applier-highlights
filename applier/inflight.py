"""A limit on AI calls that holds across threads and across separate processes.

Six workers calling the model at once made the provider refuse 45 of 110 calls. A normal semaphore only covers one
process, and the workers are separate processes. So each call also has to hold one of N lock files. If a worker
crashes, the operating system drops its lock, so a slot can never leak.
"""
import contextlib
import fcntl
import os
import random
import re
import tempfile
import threading
import time

_LOCK = threading.Lock()
_SEMS = {}


def _sem(pool, limit):
    with _LOCK:
        return _SEMS.setdefault((str(pool), int(limit)), threading.Semaphore(int(limit)))


@contextlib.contextmanager
def slot(limit, pool, slot_dir=None, timeout_s=180.0):
    deadline = time.monotonic() + timeout_s
    sem = _sem(pool, limit)
    if not sem.acquire(timeout=max(0.05, timeout_s)):
        raise TimeoutError(f'no free slot in this process after {timeout_s}s (limit={limit}, pool={pool})')
    fd = None
    try:
        folder = os.path.join(slot_dir or os.path.join(tempfile.gettempdir(), 'inflight-slots'), re.sub(r'[^a-zA-Z0-9._-]+', '_', str(pool))[:64])
        os.makedirs(folder, exist_ok=True)
        while fd is None:
            start = random.randrange(limit)         # start anywhere so workers do not all fight for slot 0
            for offset in range(limit):
                idx = (start + offset) % limit
                candidate = os.open(os.path.join(folder, f'slot-{idx:03d}.lock'), os.O_CREAT | os.O_RDWR, 0o600)
                try:
                    fcntl.flock(candidate, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fd = candidate
                    break
                except BlockingIOError:
                    os.close(candidate)
            else:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f'no free slot across processes after {timeout_s}s (limit={limit}, pool={pool})')
                time.sleep(random.uniform(0.015, 0.045))
        yield idx
    finally:
        if fd is not None:
            os.close(fd)                            # closing the file releases the lock
        sem.release()
