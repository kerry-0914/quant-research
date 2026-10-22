"""Causal signal ownership, schema and timing contracts; no execution or labels."""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
from typing import Protocol, runtime_checkable

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype

from quant_research.data.access import DatasetSpec, ValidatedBars


def utc(value: pd.Timestamp) -> pd.Timestamp:
    if not isinstance(value, pd.Timestamp) or pd.isna(value) or str(value.tz) != "UTC":
        raise ValueError("Aware UTC pandas Timestamp required")
    return value


def minutes(value: int) -> None:
    if type(value) is not int or value < 15 or value % 15 or 1440 % value:
        raise ValueError("Minutes must be a multiple of 15 dividing a UTC day")


def positive_int(value: int, name: str) -> None:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def finite_number(value: float, name: str) -> None:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, float, np.integer, np.floating)) or not np.isfinite(value):
        raise ValueError(f"{name} must be a finite real number")


def numeric(series: pd.Series, name: str, *, missing: bool = False) -> np.ndarray:
    if not is_numeric_dtype(series.dtype) or is_bool_dtype(series.dtype) or is_complex_dtype(series.dtype):
        raise ValueError(f"{name} must be real numeric")
    values = series.to_numpy(dtype=float, na_value=np.nan)
    if np.isinf(values).any() or (not missing and np.isnan(values).any()):
        raise ValueError(f"{name} contains invalid nonfinite values")
    return values


@dataclass(frozen=True, init=False)
class AlphaSpec:
    alpha_id: str
    version: str
    signal_minutes: int
    required_observations: int
    warmup_unavailable_rows: int
    missing_policy: str
    schema_version: int
    _parameters: dict

    def __init__(self, alpha_id: str, version: str, signal_minutes: int,
                 parameters: dict, required_observations: int,
                 warmup_unavailable_rows: int, missing_policy: str = "fail", schema_version: int = 1):
        if not all(isinstance(x, str) and x.strip() for x in (alpha_id, version)):
            raise ValueError("Alpha identity/version required")
        minutes(signal_minutes)
        positive_int(required_observations, "required_observations")
        if type(warmup_unavailable_rows) is not int or warmup_unavailable_rows != required_observations - 1:
            raise ValueError("Warmup must equal required observations minus one")
        if missing_policy != "fail" or type(schema_version) is not int or schema_version != 1:
            raise ValueError("Unsupported missing policy/schema")
        if not isinstance(parameters, dict) or not all(isinstance(k, str) for k in parameters):
            raise ValueError("Named JSON parameters required")
        try:
            json.dumps(parameters, sort_keys=True, allow_nan=False)
        except (ValueError, TypeError) as exc:
            raise ValueError("Finite JSON parameters required") from exc
        for key, value in dict(alpha_id=alpha_id, version=version, signal_minutes=signal_minutes,
                               required_observations=required_observations,
                               warmup_unavailable_rows=warmup_unavailable_rows,
                               missing_policy=missing_policy, schema_version=schema_version,
                               _parameters=deepcopy(parameters)).items():
            object.__setattr__(self, key, value)

    @property
    def parameters(self) -> dict:
        return deepcopy(self._parameters)


SIGNAL_COLUMNS = ("signal_id", "signal_bar_open", "signal_bar_close", "available_at", "value", "status")


def signal_id(spec: AlphaSpec, dataset: DatasetSpec, opening: pd.Timestamp) -> str:
    """Stable through causal prefixes; source artifact ID is stable, not its full hash."""
    identity = [spec.alpha_id, spec.version, spec.signal_minutes, spec.parameters,
                dataset.instrument, dataset.artifact_id, opening.isoformat()]
    return hashlib.sha256(json.dumps(identity, sort_keys=True, allow_nan=False).encode()).hexdigest()


def validate_signals(frame: pd.DataFrame, spec: AlphaSpec, dataset: DatasetSpec) -> pd.DataFrame:
    if not isinstance(spec, AlphaSpec) or not isinstance(dataset, DatasetSpec):
        raise ValueError("AlphaSpec and DatasetSpec required")
    if not isinstance(frame, pd.DataFrame) or tuple(frame.columns) != SIGNAL_COLUMNS:
        raise ValueError("Exact SignalFrame columns required")
    data = frame.copy(deep=True).reset_index(drop=True)
    for column in SIGNAL_COLUMNS[1:4]:
        if not isinstance(data[column].dtype, pd.DatetimeTZDtype) or str(data[column].dt.tz) != "UTC":
            raise ValueError("UTC signal timestamps required")
    opens = pd.DatetimeIndex(data.signal_bar_open)
    if opens.hasnans or not opens.equals(opens.floor(f"{spec.signal_minutes}min")):
        raise ValueError("Invalid signal grid")
    if len(opens) and not opens.equals(pd.date_range(opens[0], periods=len(opens), freq=f"{spec.signal_minutes}min")):
        raise ValueError("Contiguous ordered signal bars required")
    closes = data.signal_bar_open + pd.Timedelta(minutes=spec.signal_minutes)
    if not data.signal_bar_close.equals(closes.rename("signal_bar_close")) or not data.available_at.equals(closes.rename("available_at")):
        raise ValueError("Signal availability must equal completed bar close")
    if len(data) and (opens[0] < dataset.start_inclusive or closes.iloc[-1] > dataset.end_exclusive):
        raise ValueError("Signals exceed source bounds")
    expected = [signal_id(spec, dataset, t) for t in opens]
    if data.signal_id.tolist() != expected or not data.signal_id.is_unique:
        raise ValueError("Signal IDs must identify alpha/version/source intervals")
    if not data.status.isin(["valid", "warmup", "unavailable"]).all():
        raise ValueError("Unsupported signal status")
    values = numeric(data.value, "signal value", missing=True)
    valid = data.status.eq("valid").to_numpy()
    if not np.isfinite(values[valid]).all() or not np.isnan(values[~valid]).all():
        raise ValueError("Valid values must be finite; unavailable values must be NaN")
    data["value"] = values
    return data


@dataclass(frozen=True)
class SignalObservation:
    signal_id: str
    signal_bar_open: pd.Timestamp
    signal_bar_close: pd.Timestamp
    available_at: pd.Timestamp
    value: float
    status: str

    def __post_init__(self) -> None:
        if not isinstance(self.signal_id, str) or not self.signal_id:
            raise ValueError("Signal identity required")
        for t in (self.signal_bar_open, self.signal_bar_close, self.available_at):
            utc(t)
        if self.signal_bar_open >= self.signal_bar_close or self.available_at != self.signal_bar_close:
            raise ValueError("Invalid completed signal timing")
        if self.status == "valid":
            finite_number(self.value, "signal value")
        elif self.status in ("warmup", "unavailable"):
            if isinstance(self.value, (bool, np.bool_)) or not isinstance(self.value, (float, np.floating)) or not np.isnan(self.value):
                raise ValueError("Unavailable signal requires NaN")
        else:
            raise ValueError("Unknown signal status")


@dataclass(frozen=True, init=False)
class SignalFrame:
    spec: AlphaSpec
    dataset_spec: DatasetSpec
    source_identity: str
    schema_version: int
    _frame: pd.DataFrame

    def __init__(self, frame: pd.DataFrame, spec: AlphaSpec, dataset_spec: DatasetSpec,
                 source_identity: str, schema_version: int = 1):
        if not isinstance(source_identity, str) or not source_identity:
            raise ValueError("Source identity required")
        if type(schema_version) is not int or schema_version != 1:
            raise ValueError("Unsupported signal schema")
        data = validate_signals(frame, spec, dataset_spec)
        for key, value in dict(spec=spec, dataset_spec=dataset_spec, source_identity=source_identity,
                               schema_version=schema_version, _frame=data).items():
            object.__setattr__(self, key, value)

    @property
    def frame(self) -> pd.DataFrame:
        return self._frame.copy(deep=True)

    @property
    def instrument(self) -> str:
        return self.dataset_spec.instrument

    @property
    def base_minutes(self) -> int:
        return self.dataset_spec.base_minutes

    def latest(self, as_of: pd.Timestamp) -> SignalObservation | None:
        """Latest completed record, including missing records which invalidate reuse."""
        utc(as_of)
        eligible = self._frame.loc[self._frame.available_at.le(as_of)]
        if eligible.empty:
            return None
        return SignalObservation(**eligible.iloc[-1].to_dict())


def signals_from_values(completed: ValidatedBars, spec: AlphaSpec, values: pd.Series) -> SignalFrame:
    if not isinstance(completed, ValidatedBars) or completed.interval_minutes != spec.signal_minutes:
        raise ValueError("Completed bars must match alpha signal frequency")
    # Revalidate ownership boundary without modifying the existing data contract.
    bars = ValidatedBars(completed.frame, completed.spec, interval_minutes=completed.interval_minutes,
                         source_identity=completed.source_identity)
    frame = bars.frame
    if not isinstance(values, pd.Series) or not values.index.equals(frame.index):
        raise ValueError("One aligned alpha value per completed bar required")
    array = numeric(values, "alpha output", missing=True)
    status = np.where(np.arange(len(frame)) < spec.warmup_unavailable_rows, "warmup", "valid")
    warm = status == "warmup"
    if not np.isnan(array[warm]).all() or not np.isfinite(array[~warm]).all():
        raise ValueError("Computation failed: unexpected warmup or unavailable result")
    opening = frame.timestamp
    closing = opening + pd.Timedelta(minutes=spec.signal_minutes)
    output = pd.DataFrame(dict(signal_id=[signal_id(spec, bars.spec, t) for t in opening],
                               signal_bar_open=opening, signal_bar_close=closing,
                               available_at=closing, value=array, status=status))
    return SignalFrame(output, spec, bars.spec, bars.source_identity)


@runtime_checkable
class Alpha(Protocol):
    @property
    def spec(self) -> AlphaSpec: ...
    def compute(self, completed: ValidatedBars) -> SignalFrame: ...
