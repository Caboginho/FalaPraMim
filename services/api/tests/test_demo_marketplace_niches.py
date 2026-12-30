import unicodedata

from scripts.seed_demo import ALL_BUSINESSES, NICHE_BUSINESSES


def _search_text(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.lower())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def test_all_demo_marketplace_offers_have_positive_prices() -> None:
    offers = [item for business in ALL_BUSINESSES for item in business["items"]]

    assert offers
    assert all(item["price_cents"] > 0 for item in offers)


def test_requested_trade_and_transport_services_are_listed() -> None:
    services = [
        item
        for business in NICHE_BUSINESSES
        for item in business["items"]
        if item["kind"] == "service"
    ]
    names_and_categories = [
        _search_text(f"{item['name']} {item['category']}") for item in services
    ]

    for keyword in ("mecan", "eletric", "pedreiro", "motorista", "entrega"):
        assert any(keyword in value for value in names_and_categories), keyword


def test_each_added_niche_has_a_business_and_a_priceable_service() -> None:
    assert len(NICHE_BUSINESSES) == 4
    for business in NICHE_BUSINESSES:
        services = [item for item in business["items"] if item["kind"] == "service"]
        assert business["owner"]
        assert services
        assert all(item["price_cents"] > 0 for item in services)
