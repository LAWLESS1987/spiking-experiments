"""Replay, reject planted faults without relying on file pins, and replay again."""
from collections import Counter
import csv
import io
from itertools import product
import math
from pathlib import Path
import struct
import sys
import unittest
import warnings
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp19_reader as reader


def rows(files, name):
    return list(csv.DictReader(io.StringIO(files[name].decode("utf-8"))))


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = {name: (reader.ROOT / name).read_bytes() for name in reader.PINS}
        cls.weights = cls.raw["exp19_weights.npz"]
        cls.text = cls.raw["exp19_out.txt"].decode("utf-8")
        cls.runs = reader.archive(cls.weights)
        cls.log = reader.published(cls.text)
        cls.clean = reader.replay(cls.runs, cls.log)

    def tearDown(self):
        # All mutations are in memory. Every test leaves each actual input intact.
        for name, original in self.raw.items():
            self.assertEqual((reader.ROOT / name).read_bytes(), original)
        reader.verify(self.clean, reader.OUTPUT)

    def test_pins_and_reproducibility(self):
        for name, raw in self.raw.items():
            with self.assertRaisesRegex(ValueError, "input drift"):
                reader.pinned(name, raw + b" ")
        for name in self.clean:
            with self.assertRaisesRegex(ValueError, "output drift"):
                reader.verify({**self.clean, name: b""}, reader.OUTPUT)
        self.assertEqual(reader.rebuild(), self.clean)

    def test_run_coverage(self):
        first = "\n".join(self.text.splitlines()[2:5])
        for text, reason in (
            (self.text + "\n" + first, "duplicate run"),
            (self.text.replace("seed 1:", "seed 9:", 1), "published membership"),
            (self.text.replace("responses within", "omitted", 1), "unpaired run header"),
            (self.text + "\n" + first.splitlines()[-1], "unpaired response"),
        ):
            with self.assertRaisesRegex(ValueError, reason):
                reader.published(text)
        self.assertEqual(reader.published(self.text), self.log)
        missing = self.runs.copy()
        extra = {(9, "control"): missing.pop((1, "control"))}
        for bad in (missing, {**self.runs, **extra}, {**missing, **extra}):
            with self.assertRaisesRegex(ValueError, "run membership"):
                reader.replay(bad, self.log)
        self.assertEqual(reader.replay(self.runs, self.log), self.clean)

    def test_archive_membership(self):
        with zipfile.ZipFile(io.BytesIO(self.weights)) as z:
            names = z.namelist()
        for bad in (names[:-1], names + ["extra.npy"], names + names[:1], names[1:] + names[-1:]):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z, warnings.catch_warnings():
                warnings.filterwarnings("ignore", "Duplicate name:", UserWarning)
                for name in bad:
                    z.writestr(name, b"")
            with self.assertRaisesRegex(ValueError, "archive membership"):
                reader.archive(buf.getvalue())
        self.assertEqual(reader.archive(self.weights), self.runs)

    def test_array_layout(self):
        with zipfile.ZipFile(io.BytesIO(self.weights)) as z:
            raw = z.read("control_s1_n0.npy")
        for data, reason in (
            (b"!" + raw[1:], "NPY version"),
            (raw.replace(b"<f8", b"<i8", 1), "array layout"),
            (raw.replace(b"(3, 100)", b"(1, 300)", 1), "array shape"),
            (raw[:-1], "array length"),
            (raw[:-8] + struct.pack("<d", math.nan), "nonfinite"),
        ):
            with self.assertRaisesRegex(ValueError, reason):
                reader.vector(data, "<f8", (3, 100))
        self.assertEqual(reader.vector(raw, "<f8", (3, 100)), self.runs[1, "control"]["n0"])

    def test_pairing_and_channels(self):
        key = (3, "treatment")
        run = self.runs[key]
        for field, value, reason in (
            ("n0", (2.0,) + run["n0"][1:], "pair differs: n0"),
            ("b0", (2.0,) + run["b0"][1:], "pair differs: b0"),
            ("group", ((run["group"][0] + 1) % 3,) + run["group"][1:], "pair differs: group"),
            ("onset", run["onset"][:-1], "opportunity count"),
            ("onset", run["onset"][1:] + run["onset"][:1], "schedule order"),
            ("out_i", (3,) + run["out_i"][1:], "channel IDs"),
            ("out_i", run["out_i"][:-1], "spike alignment"),
            ("out_t", run["out_t"][::-1], "spike alignment"),
        ):
            with self.assertRaisesRegex(ValueError, reason):
                reader.replay({**self.runs, key: {**run, field: value}}, self.log)
        self.assertEqual(reader.replay(self.runs, self.log), self.clean)

    def test_changed_log_and_tied_weights(self):
        with self.assertRaisesRegex(ValueError, "ambiguous weight maximum"):
            reader.assignment({"b1": (1.,) * 300, "n1": (0.,) * 300})
        key = (1, "control")
        grade, mapping, counts = self.log[key]
        for changed, reason in (((grade, mapping[::-1], counts), "assignment mismatch"),
                                ((grade, mapping, counts[::-1]), "hit count mismatch")):
            with self.assertRaisesRegex(ValueError, reason):
                reader.replay(self.runs, {**self.log, key: changed})
        self.assertEqual(reader.replay(self.runs, self.log), self.clean)

    def test_inclusive_bounds_and_repeat_firing(self):
        for window, t, lo, hi in (("onset", .043, 0., .020), ("centre-4", .05, -.004, .016),
                                  ("centre-1", .05, -.001, .019), ("centre", .05, 0., .020)):
            points = (math.nextafter(t + lo, -math.inf), t + lo, t + lo, t + hi,
                      math.nextafter(t + hi, math.inf))
            run = {"out_t": points, "out_i": (2, 1, 1, 0, 2), "onset": (.043,)}
            self.assertEqual(reader.fired(run, 0, window), {0, 1})

    def test_distinct_windows_through_replay(self):
        # The archive gives identical masks for onset and centre-4. Give seed 1
        # one nonquiet pair with different masks in all four windows instead.
        runs, log = self.runs.copy(), self.log.copy()
        for arm, times, channels, counts in (
            ("control", (.047, .0685, .0695), (1, 1, 2), (0, 480, 0, 960)),
            ("treatment", (.0675,), (1,), (1, 480, 0, 480)),
        ):
            r = runs[1, arm]
            runs[1, arm] = {**r, "onset": (.048,) + r["onset"][1:], "out_t": times, "out_i": channels}
            log[1, arm] = (*log[1, arm][:2], counts)
        files = reader.replay(runs, log)
        pair = rows(files, "pairs.csv")[0]
        totals = {(r["window"], r["mapping"]): r for r in rows(files, "transitions.csv") if r["seed"] == "1"}
        # First group 1 expects channel 1, unique in control and shared in treatment.
        for window, c, t, own, fixed_c, fixed_t in (
            ("onset",    "0", "2", "QH", "QU", "QH"),
            ("centre-4", "2", "0", "UQ", "UQ", "HQ"),
            ("centre-1", "2", "2", "UH", "UU", "HH"),
            ("centre",   "6", "2", "MH", "MU", "MH"),
        ):
            self.assertEqual(pair[window + "_control_mask"], c)
            self.assertEqual(pair[window + "_treatment_mask"], t)
            for view, move in (("per_arm", own), ("control_fixed", fixed_c), ("treatment_fixed", fixed_t)):
                self.assertEqual(pair[window + "_" + view], move)
                total = totals[window, view]
                self.assertEqual((total[move], total["QQ"]), ("1", "479"))
        self.assertEqual(reader.replay(self.runs, self.log), self.clean)

    def test_shared_and_unassigned(self):
        mapping = (0, 0, 1)
        cases = [(0, set(), "Q"), (0, {0, 2}, "M"), (0, {2}, "X"),
                 (0, {1}, "W"), (1, {0}, "H"), (2, {1}, "U")]
        for group, active, expected in cases:
            self.assertEqual(reader.classify(group, active, mapping), expected)
        # Output 2 never counts as another assigned channel. A shared output counts once.
        self.assertEqual(reader.historical([0, 2], [{0, 2}, {0, 1}], mapping), (2, 2, 1, 2))

    def test_frozen_observations(self):
        responses = rows(self.clean, "responses.csv")
        self.assertEqual(len(responses), 16)
        for arm, totals in (("control", (3170, 3840, 216, 7200, 8)), ("treatment", (3543, 3840, 393, 7200, 4))):
            selected = [r for r in responses if r["arm"] == arm]
            fields = ("own_hits", "own_trials", "other_hits", "other_trials")
            observed = tuple(sum(int(r[k]) for r in selected) for k in fields)
            self.assertEqual(observed + (sum(r["original_grade"] == "fail" for r in selected),), totals)
        summary = rows(self.clean, "transitions.csv")
        original = [r for r in summary if r["window"] == "onset" and r["seed"] == "all"]
        self.assertEqual({r["mapping"]: (int(r["gains"]), int(r["losses"])) for r in original},
                         {"per_arm": (498, 456), "control_fixed": (263, 446), "treatment_fixed": (594, 155)})

    def test_independent_transition_accounting(self):
        pairs = rows(self.clean, "pairs.csv")
        self.assertEqual([(int(r["seed"]), int(r["index"])) for r in pairs],
                         list(product(range(1, 9), range(480))))
        # Independent tally from CSV transitions, including zero cells and pooled rows.
        windows = ("onset", "centre-4", "centre-1", "centre")
        modes = ("per_arm", "control_fixed", "treatment_fixed")
        matrix = rows(self.clean, "transitions.csv")
        keys = [(r["seed"], r["window"], r["mapping"]) for r in matrix]
        self.assertEqual(keys, list(product("1 2 3 4 5 6 7 8 all".split(), windows, modes)))
        for row in matrix:
            column = row["window"] + "_" + row["mapping"]
            counts = Counter(r[column] for r in pairs if row["seed"] in (r["seed"], "all"))
            n = 3840 if row["seed"] == "all" else 480
            self.assertEqual(int(row["n"]), n)
            self.assertEqual(sum(counts.values()), n)
            for a, b in product("QMXWHU", repeat=2):
                self.assertEqual(int(row[a + b]), counts[a + b])
            for j, arm in enumerate(("control", "treatment")):
                for code in "QMXWHU":
                    expected = sum(v for k, v in counts.items() if k[j] == code)
                    self.assertEqual(int(row[arm + "_" + code]), expected)
            gains = sum(v for k, v in counts.items() if k[0] != "U" and k[1] == "U")
            losses = sum(v for k, v in counts.items() if k[0] == "U" and k[1] != "U")
            self.assertEqual([int(row[k]) for k in ("gains", "losses", "net")], [gains, losses, gains - losses])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Replay)
    total = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.wasSuccessful() and result.testsRun == total > 0 and not result.skipped:
        print(f"{total}/{total} passed")
    else:
        sys.exit(1)
