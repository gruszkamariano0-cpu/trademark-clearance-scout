from tmscout.config import load_config
from tmscout.models import SourceOutcome
from tmscout.sources.base import SourceAdapter, run_adapter


class ExplodingAdapter(SourceAdapter):
    name = "Exploding"

    def search(self, mark, classes):
        raise RuntimeError("simulated failure")


def test_run_adapter_never_raises_even_on_unexpected_exception():
    config = load_config()
    adapter = ExplodingAdapter(config)
    outcome = run_adapter(adapter, "Acme", [9])
    assert isinstance(outcome, SourceOutcome)
    assert outcome.checked_programmatically is False
    assert "simulated failure" in outcome.reason
