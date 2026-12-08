"""Every public factory is a gdsfactory cell that builds with no arguments (GDSFactory+ builds each one that way)."""

import gdsfactory as gf
import pytest

from layout.couplers import edge_coupler, pulley_coupler
from layout.heaters import ring_heater
from layout.resonator import create_resonator
from layout.victor_torres import create_victor_torres_device
from layout.zhu import create_zhu_device
from tests.values import named_pdk

PUBLIC = [
    edge_coupler,
    pulley_coupler,
    create_resonator,
    ring_heater,
    create_zhu_device,
    create_victor_torres_device,
]


@pytest.fixture(autouse=True)
def _activate_fake_pdk():
    """Overrides the conftest fixture: the public factories use the generic level names."""
    named_pdk().activate()


@pytest.mark.parametrize("factory", PUBLIC, ids=lambda f: f.__name__)
def test_public_factory_builds_with_no_arguments(factory):
    c = factory()
    assert isinstance(c, gf.Component) and c.name


@pytest.mark.parametrize("factory", PUBLIC, ids=lambda f: f.__name__)
def test_rebuild_after_clear_cache(factory):
    first = factory()
    name, box = (
        first.name,
        str(first.dbbox()),
    )  # read before the cache is cleared: the old objects are destroyed by it
    gf.clear_cache()
    again = factory()
    assert again.name == name
    assert str(again.dbbox()) == box


def test_different_calls_do_not_share_or_rename_a_cell():
    a = create_resonator(radius=60.0)  # test value
    b = create_resonator(radius=61.0)  # test value
    assert a is not b and a.name != b.name
    assert a.info["radius"] == 60.0  # test value
    assert b.info["radius"] == 61.0  # test value
