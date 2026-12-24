"""Guard the published comparison against payload and input drift."""

import csv
import hashlib
import runpy
from pathlib import Path

import numpy as np
import pytest
from covers import natural

import rdh

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "benchmarks/measure.py"
pytestmark = pytest.mark.skipif(not SCRIPT.exists(), reason="needs the checkout")


@pytest.fixture
def bench():
    return runpy.run_path(str(SCRIPT))


def test_payload_is_a_fixed_prefix(bench):
    payload = bench["payload"]
    expected = payload(257)
    assert payload(1250)[:257] == expected
    assert payload(257) == expected


@pytest.mark.parametrize("rate", [-1, 0, 1e-10, float("inf"), float("nan"), 9])
def test_reject_invalid_rates(bench, rate):
    with pytest.raises(ValueError):
        bench["sizes"](natural(), [rate])


def test_bad_image_does_not_replace_boat(bench, tmp_path):
    path = tmp_path / "boat.tif"
    path.write_bytes(b"wrong file")
    with pytest.raises(ValueError, match="USC-SIPI"):
        bench["suite"](path)


def test_published_hills_scores(bench):
    cover = rdh.io.read(ROOT / "docs/demo/sample.png")
    digest = hashlib.sha256(cover.tobytes()).hexdigest()
    with (ROOT / "docs/algorithms/results.csv").open(encoding="utf-8") as stream:
        rows = [r for r in csv.DictReader(stream) if r["image"] == "Hills"]
    for method in bench["METHODS"]:
        row = next(r for r in rows if r["method"] == type(method).__name__)
        assert row["pixels_sha256"] == digest
        assert int(row["capacity_bits"]) == method.capacity(cover)
        value = bench["score"](method, cover, int(row["payload_bits"]) // 8)
        assert np.isclose(value, float(row["psnr_db"]), atol=1e-6, rtol=0)


def test_literature_comparisons_cover_both_pairings():
    with (ROOT / "docs/algorithms/literature.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    tian = [r for r in rows if r["method"] == "DifferenceExpansion"]
    for direction in ("horizontal", "vertical"):
        assert [int(r["payload_bits"]) for r in tian if r["pairing"] == direction] == [
            39568,
            63680,
            84064,
            101088,
            120616,
        ]
    for row in rows:
        assert int(row["payload_bits"]) == 8 * round(float(row["target_bits"]) / 8)
        delta = float(row["measured_db"]) - float(row["published_db"])
        assert delta == pytest.approx(float(row["delta_db"]), abs=1e-6)


def test_kodak_records_keep_unavailable_rates():
    from collections import Counter

    with (ROOT / "docs/algorithms/kodak.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    keys = {(r["image"], r["method"], r["target_bpp"]) for r in rows}
    assert len(rows) == len(keys) == 24 * 4 * 5
    assert set(Counter(r["image"] for r in rows).values()) == {20}
    for row in rows:
        fits = int(row["requested_bits"]) <= int(row["capacity_bits"])
        assert int(row["fits"]) == int(fits)
        if fits:
            assert -1 <= float(row["ssim"]) <= 1
            assert float(row["psnr_db"]) > 0
        else:
            assert not row["psnr_db"] and not row["ssim"]
    assert sum(int(r["fits"]) for r in rows) == 324
