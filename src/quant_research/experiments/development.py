"""Application-owned Task 10G-B grant; one artifact and one fixed experiment.

No JSON permission fields, root overrides, discovery or import-time data IO.
Changing this registration requires a new independent owner authorization.
"""
import hashlib
from pathlib import Path

from quant_research.data.access import DataAccessPolicy, _open_regular, _manifest
from .config import ExperimentConfig

APPROVED_PROJECT_ROOT = Path("/home/kerry/projects/quant-research")
APPROVED_CONFIG_SHA256 = "ba3d5384cd4f66476e3e707932facb49b525ea875909ee4f1ba950d2422c1915"
APPROVED_MANIFEST_SHA256 = "ca80475e35887ef922af015ea1c57f33fe4e3f50882d28f8a0947a9eda208a76"
APPROVED_CONTENT_SHA256 = "02ca4f15e6b81d41dbf8823a854e5ed4f34f282712121771cdf2f6a9292ab255"
OWNER_AUTHORIZATION_SHA256 = "7c4e338ede6638bfc6f88b971c4c8e33ed3e6201386fbbf9eabdd1d769f8f059"


def _check_request(config: ExperimentConfig, project_root: Path) -> None:
    if not isinstance(config, ExperimentConfig) or config.mode != "development":
        raise PermissionError("Only the separately authorized January Development smoke is registered")
    if project_root != APPROVED_PROJECT_ROOT:
        raise PermissionError("Development grant is restricted to the registered project root")
    if hashlib.sha256(config.canonical_bytes).hexdigest() != APPROVED_CONFIG_SHA256:
        raise PermissionError("Experiment differs from the independently approved smoke configuration")


def validate_development_policy(config: ExperimentConfig, policy: DataAccessPolicy,
                                *, project_root: Path) -> None:
    """Check independent grant, then pinned metadata; never parse market data."""
    _check_request(config, project_root)
    if not isinstance(policy, DataAccessPolicy) or not policy.read_allowed or policy.mode != "development":
        raise PermissionError("Independent Development read grant required")
    if policy.approved_spec != config.dataset or policy.root != APPROVED_PROJECT_ROOT / "data":
        raise PermissionError("Development artifact/root differs from the registered grant")
    if policy.manifest_sha256 != APPROVED_MANIFEST_SHA256:
        raise PermissionError("Manifest digest differs from independent application registration")
    with _open_regular(policy.root, config.dataset.manifest_relative_path) as (stream, info):
        if info.st_size > 65536:
            raise ValueError("Manifest exceeds 64 KiB")
        raw = stream.read(65537)
        if hashlib.sha256(raw).hexdigest() != APPROVED_MANIFEST_SHA256:
            raise ValueError("Registered manifest SHA-256 mismatch")
        manifest = _manifest(raw, config.dataset)
    if manifest["content_sha256"] != APPROVED_CONTENT_SHA256 or manifest["canonical_values_sha256"] != APPROVED_CONTENT_SHA256:
        raise ValueError("Registered dataset identity mismatch")
    if OWNER_AUTHORIZATION_SHA256 not in manifest["provisioning_approval"]:
        raise PermissionError("Owner authorization reference mismatch")


def development_policy(config: ExperimentConfig, *, project_root: Path) -> DataAccessPolicy:
    """Construct only the registered grant, independently of JSON permissions."""
    _check_request(config, project_root)
    policy = DataAccessPolicy("development", config.dataset, read_allowed=True,
        root=APPROVED_PROJECT_ROOT / "data", manifest_sha256=APPROVED_MANIFEST_SHA256)
    validate_development_policy(config, policy, project_root=project_root)
    return policy
