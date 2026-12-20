"""Compare the local working tree with 0.2.2 using the same running Everything."""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile


def measure(root, mode, term, limit):
    sys.path.insert(0, root)
    from everytools import EveryTools, SearchBuilder, RequestFlag
    from everytools.core import get_dll_loader

    if not get_dll_loader().is_db_loaded():
        raise RuntimeError("Everything database unavailable")
    et = EveryTools()
    start = perf_counter()
    if mode in ("legacy", "counts"):
        et.search(term)
        total = et.get_num_total_results(), et.get_num_total_file(), et.get_num_total_folder()
        rows = list(et.results(limit)) if mode == "legacy" else []
    else:
        builder = SearchBuilder().keywords(term).limit(limit)
        if mode == "names":
            builder.request_flags(RequestFlag.FILE_NAME | RequestFlag.PATH)
        results = builder.execute().get_results()
        total, rows = results.total_results, results.to_list()
    elapsed = 1000 * (perf_counter() - start)
    print(json.dumps([elapsed, total, rows], default=str))


def check(a, b, mode):
    if a[1] != b[1] or len(a[2]) != len(b[2]):
        raise ValueError("Result count changed during benchmark")
    for old, new in zip(a[2], b[2]):
        for key, value in old.items():
            if value == new[key]:
                continue
            missing = key in ("attributes", "run_count") or mode == "names" and key == "size"
            if missing and value in (-1, 0) and new[key] is None:
                continue
            if key in ("date_created", "date_modified") and value and new[key]:
                delta = datetime.fromisoformat(value) - datetime.fromisoformat(new[key])
                if abs(delta.total_seconds()) <= 0.000002:
                    continue
            raise ValueError(f"Result field changed: {key}")


def compare(rounds):
    root = Path(__file__).resolve().parent
    with TemporaryDirectory() as old:
        archive = Path(old) / "base.zip"
        subprocess.check_call(["git", "archive", "-o", archive, "5361a10", "everytools"], cwd=root)
        with ZipFile(archive) as source:
            source.extractall(old)
        narrow = f'"{root / "everytools" / "dll"}\\" Everything64.dll'
        for mode, term in (("modern", narrow), ("names", "ext:py"),
                           ("counts", "ext:py"), ("modern", "ext:py"), ("legacy", "ext:py")):
            times = {old: [], root: []}
            for i in range(max(rounds, 15) if "dll" in term else rounds):
                pair = {}
                for path in ([root, old] if i % 2 else [old, root]):
                    command = [sys.executable, __file__, str(path), mode, term, "10"]
                    pair[path] = json.loads(subprocess.check_output(command))
                    times[path].append(round(pair[path][0], 3))
                check(pair[old], pair[root], mode)
            ratio = median(times[old]) / median(times[root])
            print(mode, "local DLL" if term == narrow else term, pair[root][1],
                  times[old], times[root], f"{ratio:.2f}x", flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 5:
        measure(*sys.argv[1:4], int(sys.argv[4]))
    else:
        compare(int(sys.argv[1]) if len(sys.argv) == 2 else 3)
