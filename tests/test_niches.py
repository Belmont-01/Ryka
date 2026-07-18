from niches import get_niche, NICHES, DEFAULT_NICHE


def test_default_fallback():
    assert get_niche("nonexistent").id == DEFAULT_NICHE


def test_all_niches_have_four_metric_titles():
    for preset in NICHES.values():
        assert len(preset.metric_card_titles) == 4


def test_creators_preset_labels():
    creators = get_niche("creators")
    assert creators.entity_label == "Platform"
    assert "views" in creators.value_candidates
