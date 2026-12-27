"""The gate script must WORK — it is the user's one required action (Fix 2)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from app.data.sources.base import SourceError


def test_validate_sources_writes_report_even_when_all_fetches_fail(monkeypatch, tmp_path):
    import validate_sources as vs

    def boom(self, ticker, **kw):
        raise SourceError(f"{ticker}: simulated network failure")

    monkeypatch.setattr(vs.YFinanceSource, "fetch", boom)
    vs.main()

    report = Path(vs.__file__).resolve().parents[2] / "validation_report.txt"
    assert report.exists()
    text = report.read_text()
    assert "FAILED" in text and "simulated network failure" in text
    assert "Field coverage" in text
    report.unlink()  # leave the repo clean
