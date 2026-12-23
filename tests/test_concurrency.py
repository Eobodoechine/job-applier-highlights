"""These start real processes, because the bugs only showed up between processes."""
import multiprocessing as mp
import os
import time

import pytest

from applier.inflight import slot
from applier.shared_state import SharedState

CTX = mp.get_context('spawn')


def _count(path, times):
    for _ in range(times):
        s = SharedState(path, counters=['submits'], maxes=['last'], lists=['jobs'])
        s.data['submits'] += 1
        s.data['jobs'].append(os.getpid())
        s.data['last'] = time.time()
        s.save()


def _hold(folder, results):
    with slot(2, 'model', slot_dir=folder, timeout_s=30):
        begin = time.time()
        time.sleep(0.15)
        results.put((begin, time.time()))


def _crash_with_slot(folder):
    with slot(1, 'model', slot_dir=folder):
        os._exit(1)


def test_four_processes_lose_no_updates(tmp_path):
    path = str(tmp_path / 'state.json')
    workers = [CTX.Process(target=_count, args=(path, 25)) for _ in range(4)]
    [w.start() for w in workers]
    [w.join() for w in workers]
    final = SharedState(path, counters=['submits'], lists=['jobs']).data
    assert final['submits'] == 100
    assert len(final['jobs']) == 100


def test_stale_worker_does_not_overwrite_a_newer_plain_value(tmp_path):
    path = str(tmp_path / 'state.json')
    first = SharedState(path)
    first.data['stopped'] = ''
    first.save()
    a, b = SharedState(path, counters=['submits']), SharedState(path, counters=['submits'])
    a.data['stopped'] = 'daily limit'
    a.save()
    b.data['submits'] += 1
    b.save()
    assert b.data == {'submits': 1, 'stopped': 'daily limit'}


def test_the_limit_holds_across_processes(tmp_path):
    results = CTX.Queue()
    workers = [CTX.Process(target=_hold, args=(str(tmp_path), results)) for _ in range(6)]
    [w.start() for w in workers]
    spans = [results.get(timeout=60) for _ in workers]
    [w.join() for w in workers]
    busiest = max(sum(b <= t < e for b, e in spans) for t, _ in spans)
    assert busiest <= 2


def test_a_crashed_worker_gives_its_slot_back(tmp_path):
    w = CTX.Process(target=_crash_with_slot, args=(str(tmp_path),))
    w.start()
    w.join()
    with slot(1, 'model', slot_dir=str(tmp_path), timeout_s=2) as got:
        assert got == 0


def test_waiting_too_long_is_an_error_not_a_hang(tmp_path):
    with slot(1, 'busy', slot_dir=str(tmp_path)):
        with pytest.raises(TimeoutError):
            with slot(1, 'busy', slot_dir=str(tmp_path), timeout_s=0.2):
                pass
