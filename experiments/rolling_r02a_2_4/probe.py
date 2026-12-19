"""Artificial monitoring only. A guard exception aborts the entire launch."""
import json
import os
import resource
import sys
import tempfile
import time
from pathlib import Path

sentinel = sys.modules["sitecustomize"]
if not sentinel.ready or not sentinel.verify() or sentinel.inventory != (0, 1, 2):
    raise SystemExit(78)
if not Path("/project").is_mount() or not Path("/var/tmp").is_mount():
    raise SystemExit(78)
os.umask(0o077)
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
sys.path[:0] = ["/project/experiments/rolling_r02a", "/project"]
import guard
import runner

runner.verify_lock("6ecc91c10744857714cbdacc2fc590cfde532d8985389edaa9e846a8902662e3")
CLOCK = time.monotonic
case = sys.argv[1]
seconds = dict(idle=8, cpu=8, io=8, plain=8, instrumented=8, scheduler=20)[case]
events = []
frames = []


def queued():
    return int(Path("/proc/self/schedstat").read_text().split()[1])


class Recorder(guard.Monitor):
    def sample(self, pid=None, high=0):
        previous = self.last
        try:
            super().sample(pid, high)
        finally:
            # The original monitor updates last before checking the 100 ms stop.
            # Even when it raises, retain the original timestamps and re-raise.
            end = CLOCK()
            frames.append((1000*(self.last-previous), 1000*(end-self.last),
                           queued(), time.process_time_ns(), self.stats["samples"],
                           self.stats["rss"], self.stats["swap"]))


def observe(code, offset, result):
    global last
    now = time.monotonic_ns()
    events.append((sys._getframe(1).f_locals["name"], now-last))
    last = now


def setup(frame, event, arg):
    global last
    if event == "call" and frame.f_code is loop.__code__:
        sys.setprofile(None)
        m = sys.monitoring
        m.use_tool_id(4, "case_observer")
        m.register_callback(4, m.events.PY_RETURN, observe)
        for fn in (runner.ok, runner.expect):
            m.set_local_events(4, fn.__code__, m.events.PY_RETURN)
        last = time.monotonic_ns()


def loop(mon):
    global iterations, overshoot
    while CLOCK()-mon.t0 < seconds:
        if case == "io":
            guard.check(iterations < 1024, "io budget")
            with (mon.root/"artificial").open("wb") as stream:
                stream.write(b"x"*4096)
                stream.flush()
                os.fsync(stream.fileno())
        if case in ("plain", "instrumented"):
            for _ in range(32):
                runner.ok("fixture", True)
        iterations += 1
        before = CLOCK()
        time.sleep(.008)
        overshoot = max(overshoot, 1000*(CLOCK()-before)-8)
        mon.sample()


def pct(q):
    pos = q*(len(gaps)-1)
    i = int(pos)
    return gaps[i]+(pos-i)*(gaps[min(i+1,len(gaps)-1)]-gaps[i])


def elapsed(record):
    return record.ru_utime + record.ru_stime


frames.clear()
iterations = overshoot = 0
worker = "none"
failure = None
start = CLOCK()
initial = resource.getrusage(resource.RUSAGE_SELF)
first_queue = queued()
root = None
try:
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        root = Path(tmp)
        mon = Recorder(root, wall=35, cpu=32, storage=1<<20)
        if case == "cpu":
            worker = "termination unverified"
            try:
                guard.run(mon, "stress", "cpu", cancel=lambda: CLOCK()-mon.t0 >= seconds)
            except ValueError as exc:
                if str(exc) != "cancel":
                    raise
                worker = "cancelled, group reaped"
            else:
                raise RuntimeError("worker returned")
            mon.sample()
        else:
            if case == "instrumented":
                sys.setprofile(setup)
            loop(mon)
            if case in ("plain", "instrumented"):
                guard.check(len(runner.CASES) == iterations*32, "calls")
                guard.check(len(events) == (0 if case=="plain" else iterations*32), "observer")
            mon.sample()
except Exception as exc:
    failure = type(exc).__name__+":"+str(exc)[:60]
wall = CLOCK()-start
final = resource.getrusage(resource.RUSAGE_SELF)
children = resource.getrusage(resource.RUSAGE_CHILDREN)
clean = root is not None and not root.exists()
gaps = sorted(row[0] for row in frames)
if gaps:
    peak = max(range(len(frames)), key=lambda i: frames[i][0])
    row = frames[peak]
    previous = frames[peak-1] if peak else None
    metrics = dict(samples=len(gaps), completed_samples=frames[-1][4],
                   median_ms=pct(.50), p95_ms=pct(.95), p99_ms=pct(.99), max_ms=gaps[-1],
                   over_100=sum(g>100 for g in gaps), max_guard_body_ms=max(f[1] for f in frames),
                   worst_gap_index=peak, worst_gap_context=frames[max(0,peak-1):peak+2],
                   preceding_guard_body_ms=previous[1] if previous else None,
                   nearby_runqueue_ms=(row[2]-previous[2])/1e6 if previous else None)
else:
    metrics = dict(samples=0)
passed = clean and failure is None and bool(gaps) and gaps[-1]<=100
out = dict(case=case, passed=passed, failure=failure, cleanup=clean, worker=worker,
           supervisor_cpu_s=elapsed(final)-elapsed(initial), worker_cpu_s=elapsed(children),
           cpu_s=elapsed(final)-elapsed(initial)+elapsed(children), wall_s=wall,
           peak_rss_bytes=max((f[5] for f in frames),default=None),
           supervisor_hwm_kib=final.ru_maxrss, worker_hwm_kib=children.ru_maxrss,
           runqueue_ms=(queued()-first_queue)/1e6, involuntary_switches=final.ru_nivcsw-initial.ru_nivcsw,
           max_sleep_overshoot_ms=overshoot if case!="cpu" else None,
           iterations=iterations, callbacks=len(events), **metrics)
print("DIAGNOSTIC "+json.dumps(out,allow_nan=False),flush=True)
if not passed:
    raise SystemExit(80)
