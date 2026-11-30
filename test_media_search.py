from src.media_search import choose_delivery


def test_delivery_threshold_is_the_business_decision():
    results = [{"id": "near", "score": 0.81}, {"id": "far", "score": 0.62}]
    assert [item["id"] for item in choose_delivery(results)] == ["near"]
