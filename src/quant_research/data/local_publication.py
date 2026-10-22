"""Owner-scoped local Development publication; no research registration or CLI.

The reviewed Task 11H-B/C3 parser is bounded and newline-strict. This entry
point serves the owner-scoped local publication, never research registration.
"""
from datetime import datetime, timezone
import hashlib
import io
import os
from pathlib import Path

from . import local_csv as parser
from .access import (
    DatasetSpec, DataAccessPolicy, load_dataset, _open_regular, _manifest,
    QUALITY_CHECKS, _canonical_bytes, _digest,
)
from quant_research.experiments.artifacts import (
    RunWriter, canonical_json, _strict_json, verify_run, safe_root,
)

APPROVED_PROJECT_ROOT = Path("/home/kerry/projects/quant-research")
OUTPUT_PATH = Path(".cache/research/task11h_c_local/datasets")
REVIEWED_PARSER_SHA256 = "e0143547aeae3e36a61fc7d29c58e96549ccfeeb7f87314a0aaf51743a612fa0"
SOURCE_KIND = "historical_binance_api_derived_local_csv"
OWNER_REFERENCE = (
    "Task 11H-C3 owner instruction, 2026-10-21; one additional bounded Development "
    "extraction/publication authorization; no research registration or execution"
)

def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def implementation_identity() -> str:
    return _sha(Path(__file__).read_bytes())

def _approval() -> dict:
    return dict(owner_reference=OWNER_REFERENCE, source_path=str(parser.FUTURE_SOURCE_PATH),
                start=parser.START.isoformat(), end=parser.END.isoformat(),
                row_count=parser.ROW_COUNT, output_root=str(APPROVED_PROJECT_ROOT/OUTPUT_PATH),
                boundary="EOF or first OOS timestamp+comma only; never price suffix",
                original_api_provenance_accepted_as_unauthenticated=True,
                research_registration=False, research_execution=False)

def _source_lstat(source: Path):
    return os.stat(source, follow_symlinks=False)

def _snapshot(info) -> dict:
    return {name: str(getattr(info, name)) for name in (
        "st_dev", "st_ino", "st_mode", "st_size", "st_nlink", "st_mtime_ns", "st_ctime_ns")}

class _AuditedRaw:
    """One-byte raw reads only, with diagnostics limited to consumed header bytes."""
    def __init__(self, stream):
        if not isinstance(stream, io.FileIO) or stream.tell() != 0:
            raise PermissionError("Fresh unbuffered FileIO source required")
        self.stream = stream
        self.bytes_read = 0
        self.requests = 0
        self.header_mismatch = None
        self.header_newline = None
        self.header_cr_seen = False

    def read(self, size: int) -> bytes:
        if size != 1:
            raise PermissionError("Read-ahead forbidden")
        value = self.stream.read(1)
        if not isinstance(value, bytes) or len(value) > 1:
            raise ValueError("Raw stream violated byte request")
        self.requests += 1
        if self.header_mismatch is None:
            expected = ()
            if self.bytes_read < len(parser.HEADER)-1:
                expected = (parser.HEADER[self.bytes_read:self.bytes_read+1],)
            elif self.bytes_read == len(parser.HEADER)-1:
                expected = (b"\n", b"\r")
                self.header_cr_seen = value == b"\r"
                if value == b"\n":
                    self.header_newline = "LF"
            elif self.bytes_read == len(parser.HEADER) and self.header_cr_seen:
                expected = (b"\n",)
                if value == b"\n":
                    self.header_newline = "CRLF"
            if expected and value not in expected:
                self.header_mismatch = dict(offset_zero_based=self.bytes_read,
                    expected_hex="|".join(x.hex() for x in expected), observed_hex=value.hex())
        self.bytes_read += len(value)
        return value

    def evidence(self) -> dict:
        return dict(source_bytes_read=self.bytes_read, read_requests=self.requests,
                    maximum_requested_bytes=1 if self.requests else 0,
                    descriptor_position=self.stream.tell(),
                    first_header_mismatch=self.header_mismatch, header_newline=self.header_newline)

def _spec(artifact_id: str) -> DatasetSpec:
    return parser._spec(artifact_id)

def _metadata(path: Path, relative: str) -> bytes:
    with _open_regular(path, relative) as (stream, info):
        if info.st_size > 65536:
            raise ValueError("Metadata exceeds 64 KiB")
        raw = stream.read(65537)
        if len(raw) != info.st_size:
            raise ValueError("Metadata size changed")
        return raw

def _validate_candidate(path: Path) -> dict:
    """Existing independent loader reads only the newly published Development CSV.

    The exact transient policy is publication validation, not an application
    research registration. Neither existing research gate accepts this policy.
    """
    raw_manifest = _metadata(path, "canonical/manifest.json")
    decoded = _strict_json(raw_manifest)
    spec = _spec(decoded["artifact_id"])
    manifest = _manifest(raw_manifest, spec)
    raw_lineage = _metadata(path, "local_source_lineage.json")
    lineage = _strict_json(raw_lineage)
    reference = _strict_json(manifest["upstream_reference"])
    if reference != dict(kind=SOURCE_KIND, lineage_path="local_source_lineage.json",
                         lineage_sha256=_sha(raw_lineage)):
        raise ValueError("Unbound local lineage")
    if (lineage["source_kind"] != SOURCE_KIND or
        lineage["source_path"] != str(parser.FUTURE_SOURCE_PATH) or
        lineage["parser_sha256"] != REVIEWED_PARSER_SHA256 or
        lineage["publisher_sha256"] != implementation_identity() or
        lineage["canonical_csv_sha256"] != manifest["content_sha256"] or
        lineage["candle_count"] != parser.ROW_COUNT or
        lineage["development_interval"] != [parser.START.isoformat(), parser.END.isoformat()] or
        lineage["original_binance_api_response_independently_authenticated"] is not False or
        lineage["research_permission_registered"] is not False or
        lineage["authorization"] != _approval()):
        raise ValueError("Source/approval/payload lineage mismatch")
    _digest(lineage["consumed_development_prefix_sha256"])
    audit = lineage["source_read_audit"]
    count = lineage["consumed_development_prefix_bytes"]
    if (spec.artifact_id != "btc_usdm_15m_local_development_"+path.name or
        lineage["source_before"] != lineage["source_after"] or
        lineage["source_before"] != lineage["source_current"] or
        lineage["source_identity_stable"] is not True or
        lineage["boundary_in_prefix_hash"] is not False or
        lineage["source_newline"] not in ("LF", "CRLF") or
        audit["header_newline"] != lineage["source_newline"] or
        lineage["boundary"] not in ("eof", parser.END.isoformat()) or
        type(count) is not int or not 0 < count <= parser.TOTAL_BYTE_LIMIT or
        not count <= audit["source_bytes_read"] <= count+parser.TIMESTAMP_LIMIT+1 or
        audit["descriptor_position"] != audit["source_bytes_read"] or
        not audit["source_bytes_read"] <= audit["read_requests"] <= audit["source_bytes_read"]+1 or
        audit["maximum_requested_bytes"] != 1 or audit["first_header_mismatch"] is not None):
        raise ValueError("Source identity/boundary audit mismatch")
    bars = load_dataset(spec, DataAccessPolicy(
        "development", spec, root=path, manifest_sha256=_sha(raw_manifest), read_allowed=True))
    frame = bars.frame
    if not frame.timestamp.diff().dropna().eq(parser.STEP).all():
        raise ValueError("Every published timestamp step must equal exactly 15 minutes")
    return dict(row_count=len(frame), first_open=frame.timestamp.iloc[0].isoformat(),
                last_open=frame.timestamp.iloc[-1].isoformat(),
                missing_candles=0, duplicate_candles=int(frame.timestamp.duplicated().sum()),
                disordered_candles=int((frame.timestamp.diff().dropna() <= parser.STEP).eq(False).sum()),
                exact_calendar=True, finite_positive_ohlc=True, valid_high_low=True,
                finite_nonnegative_volume=True, canonical_csv_sha256=bars.source_identity,
                canonical_manifest_sha256=_sha(raw_manifest),
                source_prefix_sha256=lineage["consumed_development_prefix_sha256"],
                source_prefix_bytes=lineage["consumed_development_prefix_bytes"],
                source_newline=lineage["source_newline"],
                source_read_audit=lineage["source_read_audit"], boundary=lineage["boundary"],
                research_permission_registered=False)

def verify_publication(path: Path) -> dict:
    """Verify one completed local publication without opening the mixed source."""
    root = APPROVED_PROJECT_ROOT/OUTPUT_PATH
    path = Path(path)
    if path.parent != root:
        raise PermissionError("Only the approved local publication root")
    verify_run(path, approved_root=root)
    result = _validate_candidate(path)
    recorded = _strict_json(_metadata(path, "validation.json"))
    if recorded != result:
        raise ValueError("Recorded validation differs from independent validation")
    return result

def publish_authorized_local(source: Path = parser.FUTURE_SOURCE_PATH, *,
                             project_root: Path | None = None,
                             run_id: str | None = None) -> Path:
    """One fixed owner-authorized extraction; failures are not retried or repaired."""
    source = parser.validate_future_source_path(source)
    root = safe_root(APPROVED_PROJECT_ROOT if project_root is None else project_root)
    if root != APPROVED_PROJECT_ROOT:
        raise PermissionError("Project root differs from owner scope")
    if parser.parser_identity() != REVIEWED_PARSER_SHA256:
        raise PermissionError("Reviewed parser identity changed")
    approval = _approval()
    writer = RunWriter.create(root/OUTPUT_PATH, canonical_json(dict(
        task="11H-C3", authorization=approval,
        authorization_scope_sha256=_sha(canonical_json(approval)),
        parser_sha256=REVIEWED_PARSER_SHA256, publisher_sha256=implementation_identity(),
        research_permission_registered=False)), run_id=run_id)
    stage = "source"
    evidence = dict(source_path=str(source), source_opened=False, source_bytes_read=0,
                    research_permission_registered=False)
    try:
        with _open_regular(source.parent, source.name) as (stream, info):
            evidence.update(source_opened=True, source_before=_snapshot(info))
            audited = _AuditedRaw(stream)
            stage = "extract"
            try:
                result = parser.extract_development(audited)
            finally:
                evidence.update(audited.evidence())
                after = os.fstat(stream.fileno())
                current = _source_lstat(source)
                evidence.update(source_after=_snapshot(after), source_current=_snapshot(current))
                if _snapshot(info) != _snapshot(after) or _snapshot(info) != _snapshot(current):
                    raise ValueError("Approved source identity or metadata changed during reading")
                evidence["source_identity_stable"] = True
        frame = result.bars.frame
        payload = _canonical_bytes(frame)
        content_hash = _sha(payload)
        stage = "publish"
        artifact_id = "btc_usdm_15m_local_development_" + writer.path.name
        spec = _spec(artifact_id)
        lineage = dict(
            schema_version=1, source_kind=SOURCE_KIND, source_path=str(source),
            source_before=evidence["source_before"], source_after=evidence["source_after"],
            source_current=evidence["source_current"], source_identity_stable=True,
            development_interval=[parser.START.isoformat(), parser.END.isoformat()],
            consumed_development_prefix_sha256=result.prefix_sha256,
            consumed_development_prefix_bytes=result.prefix_bytes,
            boundary=result.boundary, boundary_in_prefix_hash=False, source_newline=result.newline,
            source_read_audit={k: evidence[k] for k in (
                "source_bytes_read", "read_requests", "maximum_requested_bytes",
                "descriptor_position", "first_header_mismatch", "header_newline")},
            canonical_csv_sha256=content_hash, candle_count=parser.ROW_COUNT,
            parser_sha256=REVIEWED_PARSER_SHA256, publisher_sha256=implementation_identity(),
            authorization=approval, authorization_scope_sha256=_sha(canonical_json(approval)),
            original_binance_api_response_independently_authenticated=False,
            research_permission_registered=False)
        raw_lineage = canonical_json(lineage)
        reference = dict(kind=SOURCE_KIND, lineage_path="local_source_lineage.json",
                         lineage_sha256=_sha(raw_lineage))
        manifest = dict(
            schema_version=1, artifact_id=artifact_id, instrument=spec.instrument, market=spec.market,
            base_minutes=15, period_start=parser.START.isoformat(), period_end=parser.END.isoformat(),
            first_open=parser.START.isoformat(), last_open=(parser.END-parser.STEP).isoformat(),
            row_count=parser.ROW_COUNT, canonical_columns=list(frame.columns),
            relative_path=spec.relative_path, byte_count=len(payload), content_sha256=content_hash,
            canonical_values_sha256=content_hash, serialization_version="canonical-ohlcv-v1",
            utc_convention="UTC bar-open", completion_semantics="available_at=open+interval",
            permitted_period="development", quality_checks={k: True for k in QUALITY_CHECKS},
            upstream_reference=canonical_json(reference).decode().strip(),
            provisioning_method="Owner-authorized bounded local API-derived CSV prefix; no repair",
            provisioning_version="task11h-c3-local-v1",
            provisioned_at=datetime.now(timezone.utc).isoformat(),
            provisioning_approval=OWNER_REFERENCE)
        raw_manifest = canonical_json(manifest)
        _manifest(raw_manifest, spec)
        writer.write("canonical/ohlcv.csv", payload)
        writer.write("local_source_lineage.json", raw_lineage)
        writer.write("canonical/manifest.json", raw_manifest)
        stage = "independent_validation"
        validation = _validate_candidate(writer.path)
        writer.write("validation.json", canonical_json(validation))
        stage = "finalize"
        writer.finalize(dict(mode="authorized_local_development_publication",
                             artifact_id=artifact_id, row_count=parser.ROW_COUNT,
                             research_permission_registered=False))
        verify_run(writer.path, approved_root=root/OUTPUT_PATH)
        return writer.path
    except BaseException as exc:
        if not (writer.path/"COMPLETED").exists():
            evidence.update(stage=stage, error_type=type(exc).__name__, error=str(exc))
            writer.write("failure_evidence.json", canonical_json(evidence))
            writer.fail(stage, type(exc).__name__, str(exc))
        raise
