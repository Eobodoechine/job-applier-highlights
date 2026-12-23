"""One JSON file that several workers update without losing each other's changes.

Read, change, write is a race: two workers both read 10, both write 11, and one application goes uncounted. Each worker
remembers what it read (the base). On save, under a lock, only its own difference is applied to what is on disk now.
"""
import copy
import fcntl
import json
import os


def _read(path):
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


class SharedState:
    def __init__(self, path, counters=(), maxes=(), lists=()):
        self.path, self.counters, self.maxes, self.lists = path, tuple(counters), tuple(maxes), tuple(lists)
        self.data = {}
        self.load()

    def load(self):
        self.data = _read(self.path)
        for k in self.counters + self.maxes:
            self.data.setdefault(k, 0)
        for k in self.lists:
            self.data.setdefault(k, [])
        self._base = copy.deepcopy(self.data)
        return self.data

    def _merge(self, disk):
        mine, base, out = self.data, self._base, dict(disk)
        for k in self.counters:
            out[k] = max(0, disk.get(k, 0) + mine.get(k, 0) - base.get(k, 0))
        for k in self.maxes:
            out[k] = max(mine.get(k, 0), disk.get(k, 0))
        for k in self.lists:
            out[k] = list(disk.get(k, [])) + list(mine.get(k, []))[len(base.get(k, [])):]
        special = set(self.counters + self.maxes + self.lists)
        for k in set(mine) - special:
            if mine[k] != base.get(k):              # a plain value: write it only if this worker changed it
                out[k] = mine[k]
        return out

    def save(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path + '.lock', 'a+') as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            self.data = self._merge(_read(self.path))
            tmp = f'{self.path}.tmp.{os.getpid()}'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)              # readers see the old file or the new one, never half of one
        self._base = copy.deepcopy(self.data)
