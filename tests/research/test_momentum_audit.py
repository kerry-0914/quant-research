import importlib.util
from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def audit(monkeypatch: pytest.MonkeyPatch):
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    spec = importlib.util.spec_from_file_location("momentum_audit", scripts / "audit_btc_momentum_research.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_independent_positional_reference(audit) -> None:
    data = pd.DataFrame({"open": [98., 102., 108., 120.], "close": [100., 105., 110., 121.]}, index=[9, 3, 7, 2])
    x, y = audit.explicit_values(data, 1, 2)
    assert x.index.tolist() == y.index.tolist() == [3]
    assert x.iloc[0] == 105 / 100 - 1
    assert y.iloc[0] == 121 / 108 - 1


def test_independent_tied_ranks_and_correlation(audit) -> None:
    assert audit.average_ranks([3., 1., 1., 2.]) == [4., 1.5, 1.5, 3.]
    assert audit.covariance_correlation([1., 2., 3.], [6., 4., 2.]) == pytest.approx(-1.)
    assert audit.reference_spearman(pd.Series([1., 1., 2., 3.]), pd.Series([1., 2., 2., 3.])) == pytest.approx(5/6)


def test_comparison_detects_nan_and_mismatch(audit) -> None:
    assert audit.comparison(pd.Series([1.]), pd.Series([float("nan")]))[1] == 1
    assert audit.comparison(pd.Series([1.]), pd.Series([1.01]))[1] == 1


def test_loader_never_parses_oos_prices(audit, tmp_path: Path) -> None:
    path = tmp_path / "synthetic.csv"
    path.write_text(
        "timestamp,open,high,low,close,volume\n"
        "2024-12-31T23:45:00+00:00,100,102,99,101,1\n"
        "2025-01-01T00:00:00+00:00,NOT_A_PRICE,NOT_A_PRICE,NOT_A_PRICE,NOT_A_PRICE,NOT_A_VOLUME\n",
        encoding="utf-8",
    )
    result = audit.load_development_only(path)
    assert len(result) == 1
    assert result.close.iloc[0] == 101
