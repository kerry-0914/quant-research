import copy
import importlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def setup(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts"))
    checkpoint = importlib.import_module("momentum_reliability_checkpoint")
    research = importlib.import_module("research_btc_momentum_reliability")
    rng = np.random.default_rng(123)
    sample = pd.DataFrame({"momentum": rng.normal(size=31), "target": rng.normal(size=31)})
    # Deliberately non-sorted order: filesystem order must never determine output.
    config = {"lookbacks": [8, 4], "horizons": [2], "lengths": [7, 3], "B": 12, "seed": 20261002}
    samples = {(n, 2): sample for n in config["lookbacks"]}
    return checkpoint, research, config, samples


def test_interrupted_resume_equals_uninterrupted_and_direct(setup, tmp_path, capsys):
    c, r, config, samples = setup
    direct = c.run_settings(samples, config, tmp_path / "direct", r.bootstrap_ics, r.ic)
    calls = []

    def interrupt(sample, length, **kwargs):
        calls.append(length)
        if len(calls) == 3:
            raise KeyboardInterrupt
        return r.bootstrap_ics(sample, length, **kwargs)

    cache = tmp_path / "resume"
    with pytest.raises(KeyboardInterrupt):
        c.run_settings(samples, config, cache, interrupt, r.ic)
    assert len(list(cache.glob("N*.json"))) == 2
    calls.clear()

    def tracked(sample, length, **kwargs):
        calls.append(length)
        return r.bootstrap_ics(sample, length, **kwargs)

    resumed = c.run_settings(samples, config, cache, tracked, r.ic)
    assert calls == [7, 3]
    assert resumed == direct
    assert [v["key"] for v in resumed] == [[8, 2, 7], [8, 2, 3], [4, 2, 7], [4, 2, 3]]
    for result in resumed:
        n, h, length = result["key"]
        np.testing.assert_array_equal(result["draws"], r.bootstrap_ics(
            samples[n, h], length, replications=config["B"], seed=config["seed"]))
    calls.clear()
    assert c.run_settings(samples, config, cache, tracked, r.ic) == direct
    assert calls == []
    output = capsys.readouterr()
    assert output.out == ""
    assert "total=4 valid=2 remaining=2" in output.err
    assert "reused checkpoint" in output.err


def test_atomic_replacement_failure_preserves_old_file(setup, tmp_path, monkeypatch):
    c, _, _, _ = setup
    path = tmp_path / "result.json"
    c.atomic_json(path, {"old": True})

    def fail(source, destination):
        assert json.loads(Path(source).read_text()) == {"new": True}
        assert Path(source).parent == destination.parent
        raise OSError("simulated replacement failure")

    monkeypatch.setattr(c.os, "replace", fail)
    with pytest.raises(OSError, match="replacement failure"):
        c.atomic_json(path, {"new": True})
    assert c.read_json(path) == {"old": True}
    assert not list(tmp_path.glob("*.tmp"))


def test_failed_setting_save_is_not_complete(setup, tmp_path, monkeypatch):
    c, r, config, samples = setup
    real_replace = c.os.replace

    def fail_setting(source, destination):
        if destination.name.startswith("N"):
            raise OSError("interrupted save")
        real_replace(source, destination)

    monkeypatch.setattr(c.os, "replace", fail_setting)
    with pytest.raises(OSError, match="interrupted save"):
        c.run_settings(samples, config, tmp_path, r.bootstrap_ics, r.ic)
    assert not list(tmp_path.glob("N*.json"))
    monkeypatch.setattr(c.os, "replace", real_replace)
    # Leftover partial temporary files from a killed process are never results.
    (tmp_path / ".pending-killed.tmp").write_text('{"draws":')
    assert len(c.run_settings(samples, config, tmp_path, r.bootstrap_ics, r.ic)) == 4


@pytest.mark.parametrize("field,value", [("seed", 9), ("B", 13), ("lengths", [3]), ("data_sha256", "changed")])
def test_incompatible_manifest_rejected_without_overwrite(setup, tmp_path, field, value):
    c, r, config, samples = setup
    c.run_settings(samples, config, tmp_path, r.bootstrap_ics, r.ic)
    before = (tmp_path / "manifest.json").read_bytes()
    changed = {**config, field: value}
    with pytest.raises(ValueError, match="Incompatible checkpoint manifest"):
        c.run_settings(samples, changed, tmp_path, lambda *a, **k: pytest.fail("computed"), r.ic)
    assert (tmp_path / "manifest.json").read_bytes() == before


@pytest.mark.parametrize("damage", ["json", "schema", "key", "fingerprint", "missing", "nan", "partial", "checksum", "statistics"])
def test_malformed_setting_rejected_before_computation(setup, tmp_path, damage):
    c, r, config, samples = setup
    c.run_settings(samples, config, tmp_path, r.bootstrap_ics, r.ic)
    path = tmp_path / "N4_H2_L3.json"
    record = c.read_json(path)
    if damage == "schema":
        record["schema"] = 99
    elif damage == "key":
        record["key"] = [96, 16, 256]
    elif damage == "fingerprint":
        record["fingerprint"] = "wrong"
    elif damage == "missing":
        del record["statistics"]
    elif damage == "nan":
        record["draws"][0][0] = float("nan")
    elif damage == "partial":
        record["draws"].pop()
    elif damage == "checksum":
        record["checksum"] = "wrong"
    elif damage == "statistics":
        record["statistics"][1] += .01
    path.write_text("{" if damage == "json" else json.dumps(record))
    (tmp_path / "N8_H2_L7.json").unlink()  # missing first setting must not run before validation
    with pytest.raises(ValueError, match="checkpoint"):
        c.run_settings(samples, config, tmp_path, lambda *a, **k: pytest.fail("computed"), r.ic)


def test_manifest_missing_or_malformed_rejected(setup, tmp_path):
    c, r, config, samples = setup
    (tmp_path / "manifest.json").write_text("[]")
    with pytest.raises(ValueError, match="Malformed checkpoint"):
        c.run_settings(samples, config, tmp_path, r.bootstrap_ics, r.ic)
    (tmp_path / "manifest.json").unlink()
    (tmp_path / "N8_H2_L7.json").write_text("{}")
    with pytest.raises(ValueError, match="without manifest"):
        c.run_settings(samples, config, tmp_path, r.bootstrap_ics, r.ic)


def test_configuration_fingerprints_data_sources_and_semantics(setup, tmp_path, monkeypatch):
    c, _, _, _ = setup
    data = pd.DataFrame({"timestamp": pd.date_range("2020-01-01", periods=2, tz="UTC"),
                         "close": [100., 101.]})
    args = (tmp_path / "unopened.csv", (4, 8), (1, 2), (16, 64), 1000, 20261002)
    config = c.configuration(data, *args)
    assert c.fingerprint(config) == c.fingerprint(dict(reversed(list(config.items()))))
    changed = data.copy()
    changed.loc[0, "close"] = np.nextafter(100., 101.)
    assert c.fingerprint(c.configuration(changed, *args)) != c.fingerprint(config)
    for key in config:
        altered = copy.deepcopy(config)
        altered[key] = "different"
        assert c.fingerprint(altered) != c.fingerprint(config)
    for name in c.SOURCE_FILES:
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes((c.ROOT / name).read_bytes())
    monkeypatch.setattr(c, "ROOT", tmp_path)
    assert c.configuration(data, *args) == config
    (tmp_path / c.SOURCE_FILES[0]).write_text("changed source")
    assert c.fingerprint(c.configuration(data, *args)) != c.fingerprint(config)
    # Synthetic boundary check only; never load OOS market files.
    data.loc[1, "timestamp"] = pd.Timestamp("2025-01-01", tz="UTC")
    with pytest.raises(ValueError, match="Development-only"):
        c.configuration(data, *args)


def test_main_report_identical_after_resume(setup, tmp_path, monkeypatch, capsys):
    c, r, _, _ = setup
    close = 100 + np.random.default_rng(72).normal(size=60)
    data = pd.DataFrame({"timestamp": pd.date_range("2020-01-01", periods=60, freq="15min", tz="UTC"),
                         "open": close, "high": close+1, "low": close-1, "close": close, "volume": 1.})
    monkeypatch.setattr(r, "load_development_only", lambda path: data)
    monkeypatch.setattr(r, "LOOKBACKS", (8, 4))
    monkeypatch.setattr(r, "HORIZONS", (2,))
    monkeypatch.setattr(r, "BLOCK_LENGTHS", (7, 3))
    monkeypatch.setattr(r, "B", 12)
    monkeypatch.setattr(r, "DEFAULT_CACHE", tmp_path / "direct")
    r.main()
    direct = capsys.readouterr().out
    monkeypatch.setattr(r, "DEFAULT_CACHE", tmp_path / "resume")
    real_bootstrap = r.bootstrap_ics
    calls = []

    def interrupted(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return real_bootstrap(*args, **kwargs)

    monkeypatch.setattr(r, "bootstrap_ics", interrupted)
    with pytest.raises(KeyboardInterrupt):
        r.main()
    assert capsys.readouterr().out == ""  # progress only while incomplete
    monkeypatch.setattr(r, "bootstrap_ics", real_bootstrap)
    r.main()
    resumed = capsys.readouterr()
    assert resumed.out == direct
    assert "total=4 valid=1 remaining=3" in resumed.err


def test_unexpected_setting_file_rejected(setup, tmp_path):
    c, r, config, samples = setup
    c.run_settings(samples, config, tmp_path, r.bootstrap_ics, r.ic)
    (tmp_path / "N96_H16_L256.json").write_text("{}")
    with pytest.raises(ValueError, match="Unexpected checkpoint"):
        c.run_settings(samples, config, tmp_path, r.bootstrap_ics, r.ic)
