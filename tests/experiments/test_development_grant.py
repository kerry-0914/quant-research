"""Registered Development gate tests use invented temporary January CSVs only."""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quant_research.data.access import DataAccessPolicy, _canonical_bytes, load_dataset
from quant_research.experiments import development as grant
from quant_research.experiments.artifacts import canonical_json, verify_run
from quant_research.experiments.config import parse_config
from quant_research.experiments.runner import preflight, run_experiment


@pytest.fixture
def approved(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2]
    config = parse_config((root / "configs/acceptance/close_sma96_sign_development.json").read_bytes())
    spec = config.dataset
    times = pd.date_range(spec.start_inclusive, spec.end_exclusive, freq="15min", inclusive="left")
    # Invented, non-market values and complete permitted calendar.
    frame = pd.DataFrame(dict(timestamp=times, open=100., high=101., low=99., close=100., volume=0.))
    raw = _canonical_bytes(frame)
    digest = hashlib.sha256(raw).hexdigest()
    manifest = dict(schema_version=1, artifact_id=spec.artifact_id, instrument=spec.instrument,
        market=spec.market, base_minutes=15, period_start=spec.start_inclusive.isoformat(),
        period_end=spec.end_exclusive.isoformat(), first_open=spec.start_inclusive.isoformat(),
        last_open=times[-1].isoformat(), row_count=len(times), canonical_columns=list(frame.columns),
        relative_path=spec.relative_path, byte_count=len(raw), content_sha256=digest,
        canonical_values_sha256=digest, serialization_version="canonical-ohlcv-v1",
        utc_convention="UTC bar-open", completion_semantics="available_at=open+interval",
        permitted_period="development", quality_checks={k: True for k in
            ("schema", "calendar", "finite", "positive_prices", "nonnegative_volume")},
        upstream_reference="invented test input", provisioning_method="invented",
        provisioning_version="test", provisioned_at="2026-10-14T00:00:00+00:00",
        provisioning_approval="invented fixture reference " + grant.OWNER_AUTHORIZATION_SHA256)
    manifest_bytes = canonical_json(manifest)
    data_root = tmp_path / "data"
    path = data_root / spec.relative_path
    path.parent.mkdir(parents=True)
    path.write_bytes(raw)
    (data_root / spec.manifest_relative_path).write_bytes(manifest_bytes)
    monkeypatch.setattr(grant, "APPROVED_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(grant, "APPROVED_CONTENT_SHA256", digest)
    monkeypatch.setattr(grant, "APPROVED_MANIFEST_SHA256", hashlib.sha256(manifest_bytes).hexdigest())
    return config, data_root, manifest


def denied(*args, **kwargs):
    raise AssertionError("Unauthorized market IO or execution attempted")


def test_development_default_is_open_without_changing_january_grant(approved, tmp_path, monkeypatch):
    config, _, _ = approved
    monkeypatch.setattr(grant, "_open_regular", denied)
    assert preflight(config, project_root=tmp_path)["status"] == "ready"


def test_registered_policy_checks_only_manifest(approved, tmp_path, monkeypatch):
    config, data_root, _ = approved
    original = grant._open_regular
    calls = []
    def metadata_only(root, relative):
        calls.append(relative)
        assert relative.endswith("manifest.json")
        return original(root, relative)
    monkeypatch.setattr(grant, "_open_regular", metadata_only)
    policy = grant.development_policy(config, project_root=tmp_path)
    assert policy.root == data_root and policy.read_allowed
    assert preflight(config, policy, project_root=tmp_path)["status"] == "ready"
    assert calls == [config.dataset.manifest_relative_path] * 2


@pytest.mark.parametrize("field", ["experiment", "cost", "capital", "frequency", "path", "period", "research", "reporting", "seed"])
def test_config_cannot_self_unlock(approved, tmp_path, monkeypatch, field):
    config, _, _ = approved
    value = config.to_dict()
    if field == "experiment": value["experiment_id"] = "another"
    elif field == "cost": value["cost_scenarios"][0]["slippage_bps"] = 3
    elif field == "capital": value["initial_equity"] = 100001
    elif field == "frequency": value["strategy"]["rebalance_minutes"] = 30
    elif field == "path": value["dataset"]["relative_path"] = "development/other.csv"
    elif field == "period": value["dataset"]["end_exclusive"] = "2020-03-01T00:00:00+00:00"
    elif field == "research": value["research"] = dict(enabled=True, target=dict(id="next_open_close", H=1), groups=[], inference=None)
    elif field == "reporting": value["reporting"]["html"] = False
    elif field == "seed": value["seed"] += 1
    config = parse_config(value)
    monkeypatch.setattr(grant, "_open_regular", denied)
    with pytest.raises(PermissionError):
        grant.development_policy(config, project_root=tmp_path)


@pytest.mark.parametrize("case", ["root", "digest", "denied", "spec"])
def test_independent_policy_mismatch_before_metadata(approved, tmp_path, monkeypatch, case):
    config, data_root, _ = approved
    digest = grant.APPROVED_MANIFEST_SHA256
    spec = config.dataset
    if case == "root": data_root = tmp_path / "other"
    elif case == "digest": digest = "0" * 64
    elif case == "spec":
        value = config.to_dict()
        value["dataset"]["artifact_id"] = "other"
        spec = parse_config(value).dataset
    policy = DataAccessPolicy("development", spec, root=data_root, manifest_sha256=digest, read_allowed=case != "denied")
    monkeypatch.setattr(grant, "_open_regular", denied)
    assert preflight(config, policy, project_root=tmp_path)["status"] == "blocked"


def test_project_override_denied_before_read(approved, tmp_path, monkeypatch):
    config, _, _ = approved
    monkeypatch.setattr(grant, "_open_regular", denied)
    with pytest.raises(PermissionError):
        grant.development_policy(config, project_root=tmp_path / "other")


@pytest.mark.parametrize("case", ["changed_hash", "wrong_scope", "wrong_data_hash", "wrong_approval", "missing"])
def test_manifest_invalid_before_market_parsing(approved, tmp_path, monkeypatch, case):
    config, data_root, manifest = approved
    policy = grant.development_policy(config, project_root=tmp_path)
    path = data_root / config.dataset.manifest_relative_path
    if case == "missing":
        path.unlink()
    else:
        if case == "wrong_scope": manifest["period_end"] = "2026-02-01T00:00:00+00:00"
        elif case == "wrong_data_hash": manifest["content_sha256"] = "0" * 64
        elif case == "wrong_approval": manifest["provisioning_approval"] = "unauthorized"
        else: manifest["upstream_reference"] = "changed"
        raw = canonical_json(manifest)
        path.write_bytes(raw)
        if case != "changed_hash":
            # Test the schema/identity guard even with an independently pinned bad test manifest.
            monkeypatch.setattr(grant, "APPROVED_MANIFEST_SHA256", hashlib.sha256(raw).hexdigest())
            policy = DataAccessPolicy("development", config.dataset, root=data_root,
                manifest_sha256=grant.APPROVED_MANIFEST_SHA256, read_allowed=True)
    import quant_research.experiments.runner as runner
    monkeypatch.setattr(runner, "load_dataset", denied)
    assert preflight(config, policy, project_root=tmp_path)["status"] == "blocked"
    with pytest.raises(PermissionError):
        run_experiment(config, policy, project_root=tmp_path)
    assert not (tmp_path / ".cache").exists()


def test_registered_manifest_symlink_denied(approved, tmp_path):
    config, data_root, _ = approved
    path = data_root / config.dataset.manifest_relative_path
    other = tmp_path / "outside.json"
    other.write_bytes(path.read_bytes())
    path.unlink()
    path.symlink_to(other)
    with pytest.raises(OSError):
        grant.development_policy(config, project_root=tmp_path)
    policy = DataAccessPolicy("development", config.dataset, root=data_root,
        manifest_sha256=grant.APPROVED_MANIFEST_SHA256, read_allowed=True)
    assert preflight(config, policy, project_root=tmp_path)["status"] == "blocked"


def test_invented_registered_pipeline_and_historical_label(approved, tmp_path):
    config, _, _ = approved
    policy = grant.development_policy(config, project_root=tmp_path)
    bars = load_dataset(config.dataset, policy)
    assert len(bars.frame) == 2976 and bars.quality["access_verified"]
    result = run_experiment(config, policy, project_root=tmp_path)
    verified = verify_run(result.path, approved_root=tmp_path / ".cache/experiments")
    assert b"Authorized January Development engineering smoke" in verified.artifacts["report.md"]
    assert b"Invented synthetic engineering run" not in verified.artifacts["report.md"]
    provenance = json.loads(verified.artifacts["provenance.json"])
    assert provenance["dataset"]["approved_manifest_sha256"] == grant.APPROVED_MANIFEST_SHA256
    assert provenance["dataset"]["fixture_seed"] is None
    assert result.status == "completed"


def test_cli_registered_validate_only_has_no_market_io(approved, tmp_path, monkeypatch, capsys):
    config, _, _ = approved
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("task10gb_cli", root / "scripts/run_experiment.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    folder = tmp_path / "configs"
    folder.mkdir()
    (folder / "smoke.json").write_bytes(config.canonical_bytes)
    monkeypatch.setattr(cli, "run_experiment", denied)
    assert cli.main(["--config", "configs/smoke.json", "--mode", "development", "--validate-only"],
                    project_root=tmp_path) == 0
    assert "no market-data or execution IO" in capsys.readouterr().out
    assert not (tmp_path / ".cache").exists()

def test_cli_symlink_manifest_is_blocked_without_execution(approved, tmp_path, monkeypatch, capsys):
    config, data_root, _ = approved
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("task10gb_cli_denied", root / "scripts/run_experiment.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    folder = tmp_path / "configs"
    folder.mkdir()
    (folder / "smoke.json").write_bytes(config.canonical_bytes)
    path = data_root / config.dataset.manifest_relative_path
    other = tmp_path / "outside.json"
    other.write_bytes(path.read_bytes())
    path.unlink()
    path.symlink_to(other)
    import quant_research.data.access as access
    import quant_research.experiments.runner as runner
    monkeypatch.setattr(access, "_read_csv", denied)
    monkeypatch.setattr(runner, "run_backtest", denied)
    assert cli.main(["--config", "configs/smoke.json", "--mode", "development"],
                    project_root=tmp_path) == 1
    assert "Experiment failed at data" in capsys.readouterr().err
    assert not list((tmp_path/".cache/experiments").rglob("COMPLETED"))
