"""Descriptive replay of exp19 training events. No simulator or general NPZ loader.

python -I exp19_reader.py                 # verify the shipped CSVs
python -I exp19_reader.py --save NEW_DIR  # write a separate deterministic copy
"""
import argparse
import ast
from bisect import bisect_left, bisect_right
from collections import Counter
import csv
import hashlib
import io
from itertools import product
import math
from pathlib import Path
import re
import struct
import zipfile

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "docs" / "exp19_reader"
PINS = {
    "exp19_weights.npz": "40c61bcac3e66ef587dd24f22898f116ec698f14cefc1f9894d57fa36bc160b8",
    "exp19_out.txt": "9fd44a00bf4289be256c222499bf710a9ec9ebbb154dea403d5e02c7124a04c7",
}
SEEDS = range(1, 9)
ARMS = ("control", "treatment")
RUNS = tuple(product(SEEDS, ARMS))
SIZE = 480
CHANNELS = range(3)
# One original onset window, then the three exploratory windows in exp19_posthoc.py.
WINDOWS = {"onset": (0, .020), "centre-4": (-.004, .016),
           "centre-1": (-.001, .019), "centre": (0, .020)}
# Indices into each pair of final group assignments, control first.
READERS = {"per_arm": (0, 1), "control_fixed": (0, 0), "treatment_fixed": (1, 1)}
CODES = "QMXWHU"
TRANSITIONS = tuple(a + b for a, b in product(CODES, repeat=2))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pinned(name, raw):
    data = raw.replace(b"\r\n", b"\n") if name.endswith(".txt") else raw
    require(hashlib.sha256(data).hexdigest() == PINS[name], "input drift: " + name)
    return data


def vector(data, dtype, shape):
    """Only the finite little-endian numeric arrays in the pinned NPY v1 archive."""
    require(data[:8] == b"\x93NUMPY\x01\x00", "NPY version")
    offset = 10 + int.from_bytes(data[8:10], "little")
    header = ast.literal_eval(data[10:offset].decode("ascii").strip())
    actual = header["shape"]
    require(header["descr"] == dtype and header["fortran_order"] is False, "array layout")
    require(actual == shape if shape is not None else len(actual) == 1, "array shape")
    fmt = "<" + str(math.prod(actual)) + {"<f8": "d", "<i8": "q", "<i4": "i"}[dtype]
    require(struct.calcsize(fmt) == len(data) - offset, "array length")
    values = struct.unpack_from(fmt, data, offset)
    require(all(map(math.isfinite, values)), "nonfinite value")
    return values


def archive(data):
    fields = ("n0", "b0", "n1", "b1", "onset", "group", "out_i", "out_t")
    counters = ("n_pot10", "n_pot100", "n_dep10", "n_dep100", "dw_pot10", "dw_dep10")
    expected = {f"{arm}_s{seed}_{f}.npy" for seed, arm in RUNS for f in fields + counters}
    runs = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        require(len(names) == len(expected) and set(names) == expected, "archive membership")
        for seed, arm in RUNS:
            def read(field, dtype, shape):
                return vector(z.read(f"{arm}_s{seed}_{field}.npy"), dtype, shape)

            run = {f: read(f, "<f8", (3, 100)) for f in ("n0", "b0", "n1", "b1")}
            run["onset"] = read("onset", "<f8", (SIZE,))
            run["group"] = read("group", "<i8", (SIZE,))
            run["out_t"] = read("out_t", "<f8", None)
            run["out_i"] = read("out_i", "<i4", (len(run["out_t"]),))
            runs[seed, arm] = run
    return runs


def published(text):
    """Bind each response line to its own run. The original grades remain labels."""
    result = {}
    pending = None
    for line in text.splitlines():
        if " seed " in line and " claim=" in line:
            m = re.match(r"(\w+)\s+seed (\d+): (PASS|fail) claim=\[([0-2], [0-2], [0-2])\]", line)
            require(m and pending is None, "unpaired run header")
            pending = int(m[2]), m[1]
            require(pending not in result, "duplicate run")
            grade, mapping = m[3], tuple(map(int, m[4].split(", ")))
        if "responses within" in line:
            m = re.match(r"\s*responses within 20 ms: own (\d+)/(\d+) \([^)]+\), other (\d+)/(\d+) ", line)
            require(m and pending is not None, "unpaired response")
            result[pending] = grade, mapping, tuple(map(int, m.groups()))
            pending = None
    require(pending is None and set(result) == set(RUNS), "published membership")
    return result


def assignment(run):
    # All groups have 20 inputs. Compare sums rather than divide each by 20.
    def winner(group):
        scores = []
        for k in CHANNELS:
            start = 100 * k + 20 * group
            scores.append(math.fsum(run["n1"][i] + run["b1"][i] for i in range(start, start + 20)))
        require(scores.count(max(scores)) == 1, "ambiguous weight maximum")
        return scores.index(max(scores))
    return tuple(map(winner, CHANNELS))


def centre(i):
    return .05 + .25 * i


def aligned(control, treatment):
    for field in ("n0", "b0", "group"):
        require(control[field] == treatment[field], "pair differs: " + field)
    for r in (control, treatment):
        require(len(r["group"]) == len(r["onset"]) == SIZE, "opportunity count")
        require(set(r["group"]) == set(CHANNELS) and set(r["out_i"]) <= set(CHANNELS), "channel IDs")
        require(len(r["out_i"]) == len(r["out_t"]) and tuple(sorted(r["out_t"])) == r["out_t"],
                "spike alignment")
        # Each onset must belong to its own scheduled centre's half-period.
        require(all(abs(t - centre(i)) < .125 for i, t in enumerate(r["onset"])), "schedule order")


def fired(run, i, window):
    left, right = WINDOWS[window]
    t = run["onset"][i] if window == "onset" else centre(i)
    start = bisect_left(run["out_t"], t + left)
    end = bisect_right(run["out_t"], t + right)
    return set(run["out_i"][start:end])


def historical(groups, events, mapping):
    """Other opportunities use distinct assigned channels, excluding this group's."""
    own = sum(mapping[g] in active for g, active in zip(groups, events, strict=True))
    other = sum(len(active.intersection(mapping)) for active in events) - own
    return own, len(groups), other, len(groups) * (len(set(mapping)) - 1)


def classify(group, active, mapping):
    if not active:
        return "Q"  # quiet
    if len(active) > 1:
        return "M"  # multiple channels, including any unassigned ones
    k, = active
    if k not in mapping:
        return "X"  # sole unassigned channel
    if k != mapping[group]:
        return "W"  # assigned elsewhere
    return "H" if mapping.count(k) > 1 else "U"  # shared or unique match


def csv_bytes(header, rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def summary(transitions):
    left = Counter()
    right = Counter()
    for (a, b), n in transitions.items():
        left[a] += n
        right[b] += n
    gains = right["U"] - transitions["UU"]
    losses = left["U"] - transitions["UU"]
    return [sum(left.values()), gains, losses, gains - losses,
            *(side[k] for side in (left, right) for k in CODES),
            *(transitions[k] for k in TRANSITIONS)]


def replay(runs, saved):
    require(set(runs) == set(saved) == set(RUNS), "run membership")
    arms, events, totals = [], [], []
    # Reconstruct all original hit fractions before applying any new criterion.
    for seed in SEEDS:
        aligned(*(runs[seed, a] for a in ARMS))
    for key in RUNS:
        r = runs[key]
        grade, original, counts = saved[key]
        mapping = assignment(r)
        require(mapping == original, f"assignment mismatch {key}")
        active = [fired(r, i, "onset") for i in range(SIZE)]
        hits = historical(r["group"], active, mapping)
        require(hits == counts, f"hit count mismatch {key}")
        arms.append([*key, grade, *mapping, *hits])

    pooled = {(win, view): Counter() for win in WINDOWS for view in READERS}
    for seed in SEEDS:
        pair = [runs[seed, a] for a in ARMS]
        maps = [saved[seed, a][1] for a in ARMS]
        counts = {key: Counter() for key in pooled}
        for i, g in enumerate(pair[0]["group"]):
            row = [seed, i, g, pair[0]["onset"][i], pair[1]["onset"][i]]
            for win in WINDOWS:
                c, t = (fired(r, i, win) for r in pair)
                row.extend(sum(1 << k for k in active) for active in (c, t))
                for view, (a, b) in READERS.items():
                    move = classify(g, c, maps[a]) + classify(g, t, maps[b])
                    counts[win, view][move] += 1
                    row.append(move)
            events.append(row)
        for (win, view), moves in counts.items():
            totals.append([seed, win, view, *summary(moves)])
            pooled[win, view].update(moves)
    for (win, view), moves in pooled.items():
        totals.append(["all", win, view, *summary(moves)])

    return {
        "responses.csv": csv_bytes(
            ["seed", "arm", "original_grade", "map0", "map1", "map2",
             "own_hits", "own_trials", "other_hits", "other_trials"], arms),
        "pairs.csv": csv_bytes(
            ["seed", "index", "group", "control_onset_s", "treatment_onset_s",
             *(f"{w}_{k}" for w in WINDOWS for k in ("control_mask", "treatment_mask", *READERS))], events),
        "transitions.csv": csv_bytes(
            ["seed", "window", "mapping", "n", "gains", "losses", "net",
             *(f"{arm}_{k}" for arm in ARMS for k in CODES), *TRANSITIONS], totals),
    }


def rebuild():
    inputs = {name: pinned(name, (ROOT / name).read_bytes()) for name in PINS}
    return replay(archive(inputs["exp19_weights.npz"]), published(inputs["exp19_out.txt"].decode("utf-8")))


def verify(files, folder):
    for name, data in files.items():
        require((folder / name).read_bytes().replace(b"\r\n", b"\n") == data, "output drift: " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path, help="write a copy into a new directory")
    args = parser.parse_args()
    files = rebuild()
    if args.save is not None:
        args.save.mkdir(exist_ok=False)
        for name, data in files.items():
            (args.save / name).write_bytes(data)
    verify(files, args.save or OUTPUT)
    for name, data in files.items():
        print(f"{name}  {len(data.splitlines()) - 1} rows  {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
