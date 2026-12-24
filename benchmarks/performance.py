"""Time the published wheel in fresh Linux subprocesses on the Hills sample."""

import csv
import json
import statistics
import subprocess
import sys
from pathlib import Path
from time import perf_counter_ns

import numpy as np
from measure import METHODS, ROOT, payload, sizes

import rdh


def run(index, rate):
    import resource

    method = METHODS[index]
    cover = rdh.io.read(ROOT / "docs/demo/sample.png")
    size = sizes(cover, [rate])[0]
    data = payload(size)
    records = []
    for _ in range(6):
        start = perf_counter_ns()
        marked = method.embed(cover, data)
        middle = perf_counter_ns()
        message, restored = method.extract(marked)
        end = perf_counter_ns()
        if message != data or not np.array_equal(cover, restored):
            raise RuntimeError("Round trip failed")
        records.append(((middle - start) / 1e6, (end - middle) / 1e6))
        del marked, restored
    medians = [round(statistics.median(x), 2) for x in zip(*records[1:], strict=True)]
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    return [type(method).__name__, rate, size * 8, *medians, round(peak, 1)]


if __name__ == "__main__":
    if sys.platform != "linux":
        raise SystemExit("This RSS measurement requires Linux")
    if len(sys.argv) == 3:
        print(json.dumps(run(int(sys.argv[1]), float(sys.argv[2]))))
    else:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(
            ["method", "target_bpp", "bits", "embed_ms", "extract_ms", "peak_mib"]
        )
        for i in range(len(METHODS)):
            for rate in ("0.01", "0.05", "0.1"):
                if i == 0 and rate != "0.01":
                    continue
                cmd = [sys.executable, str(Path(__file__).resolve()), str(i), rate]
                writer.writerow(json.loads(subprocess.check_output(cmd)))
