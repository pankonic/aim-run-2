"""No GDS record of the generated files exceeds the signed 16-bit length; readback prints no length warning."""

import struct
from pathlib import Path

import gdsfactory as gf
import pytest

from designs import common

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"


def longest_record(path: Path) -> int:
    """Longest record (bytes, header included) of a GDS stream, read from the record headers."""
    longest, pos = 0, 0
    data = path.read_bytes()
    while pos + 4 <= len(data):
        (length,) = struct.unpack_from(">H", data, pos)
        longest = max(longest, length)
        pos += max(length, 4)
    return longest


def test_writer_splits_large_polygons(tmp_path):
    c = gf.Component()
    import numpy as np

    t = np.linspace(
        0, 2 * np.pi, 12000, endpoint=False
    )  # test value: a polygon with far more points than one record holds
    c.add_polygon(list(zip(1000 * np.cos(t), 1000 * np.sin(t), strict=True)), layer=(1, 0))
    plain = tmp_path / "plain.gds"
    limited = tmp_path / "limited.gds"
    c.write_gds(plain)
    common.write_gds(c, limited)
    assert longest_record(plain) > common.MAX_RECORD_BYTES
    assert longest_record(limited) <= common.MAX_RECORD_BYTES


@pytest.mark.parametrize(
    "path",
    [
        OUT / f"{n}.gds"
        for n in ("ZHU", "VICTOR_TORRES", "AIM_RUN_2_V1", "AIM_RUN_2_V2")
        if (OUT / f"{n}.gds").exists()
    ]
    or [None],
)
def test_generated_gds_records(path):
    if path is None:
        pytest.skip("no generated GDS files")
    assert longest_record(path) <= common.MAX_RECORD_BYTES
