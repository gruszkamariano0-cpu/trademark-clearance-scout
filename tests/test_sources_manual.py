from tmscout.config import load_config
from tmscout.sources import ukipo_manual, wipo_manual
from tmscout.sources.euipo import EUIPOAdapter
from tmscout.sources.uspto_search import USPTOSearchAdapter


def test_wipo_always_manual():
    config = load_config()
    outcome = wipo_manual.search(config, "Acme", [9])
    assert outcome.checked_programmatically is False
    assert outcome.manual_search_url
    assert "Acme" in outcome.manual_instructions


def test_ukipo_always_manual():
    config = load_config()
    outcome = ukipo_manual.search(config, "Acme", [9])
    assert outcome.checked_programmatically is False
    assert outcome.manual_search_url
    assert "Acme" in outcome.manual_instructions


def test_uspto_degrades_gracefully_without_api_key(monkeypatch):
    monkeypatch.delenv("USPTO_API_KEY", raising=False)
    config = load_config()
    assert config.uspto_api_key is None
    adapter = USPTOSearchAdapter(config)
    outcome = adapter.search("Acme", [9])
    assert outcome.checked_programmatically is False
    assert "USPTO_API_KEY" in outcome.reason
    assert outcome.manual_search_url


def test_euipo_degrades_gracefully_without_credentials(monkeypatch):
    monkeypatch.delenv("EUIPO_CLIENT_ID", raising=False)
    monkeypatch.delenv("EUIPO_CLIENT_SECRET", raising=False)
    config = load_config()
    adapter = EUIPOAdapter(config)
    outcome = adapter.search("Acme", [9])
    assert outcome.checked_programmatically is False
    assert "EUIPO_CLIENT_ID" in outcome.reason
    assert outcome.manual_search_url
