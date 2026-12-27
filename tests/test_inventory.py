from pqcplan import GENERATOR_VERSION, generate_inventory
from pqcplan.inventory import inventory_hash

# If this fails you changed the generator: bump GENERATOR_VERSION and update.
GOLDEN_V1_0_SEED0 = "717124f2d2dc2aef3a47a87fd0e7e16f903b9f20f230f95c324468cf37d2b256"


def test_golden_hash_pins_generator_version():
    assert GENERATOR_VERSION == "pqcplan-inventory-v1.0"
    assert inventory_hash(generate_inventory(60, 0, 0.3)) == GOLDEN_V1_0_SEED0


def test_deterministic_and_blocked_share_nested():
    a = generate_inventory(60, seed=5, vendor_blocked_share=0.2)
    assert a == generate_inventory(60, seed=5, vendor_blocked_share=0.2)
    c = generate_inventory(60, seed=5, vendor_blocked_share=0.5)
    assert sum(x.vendor_blocked for x in a) == 12
    assert sum(x.vendor_blocked for x in c) == 30
    for x, y in zip(a, c):
        assert (x.category, x.data_lifetime_years) == (y.category, y.data_lifetime_years)
        if x.vendor_blocked:
            assert y.vendor_blocked


def test_retention_floor_never_exceeds_lifetime():
    for a in generate_inventory(200, seed=1):
        assert 0 <= a.retention_floor_years <= a.data_lifetime_years
