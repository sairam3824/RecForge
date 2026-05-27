from apps.api.app.services.experiment_service import choose_variant_key


def test_variant_assignment_is_deterministic() -> None:
    variant_a = choose_variant_key(42, "home_feed_v1", ["A", "B", "C"])
    variant_b = choose_variant_key(42, "home_feed_v1", ["A", "B", "C"])
    assert variant_a == variant_b

