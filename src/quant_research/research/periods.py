"""Authoritative Research Protocol V1 periods, using UTC candle-open times."""

from dataclasses import dataclass

import pandas as pd

from quant_research.data.models import validate_ohlcv


@dataclass(frozen=True)
class ResearchPeriod:
    """An immutable UTC half-open interval [start, end)."""

    name: str
    start: pd.Timestamp
    end: pd.Timestamp

    def __post_init__(self) -> None:
        for label, value in (("start", self.start), ("end", self.end)):
            if (
                not isinstance(value, pd.Timestamp)
                or pd.isna(value)
                or value.tz is None
                or str(value.tz) != "UTC"
            ):
                raise ValueError(f"Period {label} must be a timezone-aware UTC pandas.Timestamp.")
        if self.start >= self.end:
            raise ValueError("Period start must be < end.")


DEVELOPMENT = ResearchPeriod(
    name="Development / IS",
    start=pd.Timestamp("2020-01-01", tz="UTC"),
    end=pd.Timestamp("2025-01-01", tz="UTC"),
)
VALIDATION_OOS = ResearchPeriod(
    name="Validation OOS",
    start=DEVELOPMENT.end,
    end=pd.Timestamp("2026-01-01", tz="UTC"),
)
FINAL_OOS = ResearchPeriod(
    name="Final untouched OOS",
    start=VALIDATION_OOS.end,
    end=pd.Timestamp("2026-07-01", tz="UTC"),
)


def slice_period(
    df: pd.DataFrame,
    period: ResearchPeriod,
    *,
    confirm_final_oos: bool = False,
) -> pd.DataFrame:
    """Validate, select candle opens in [start, end), and validate the copy.

    Periods overlapping FINAL_OOS require confirm_final_oos=True, including
    custom periods. This is an accidental-access guardrail, not a security
    boundary. No dates are clipped, rows repaired, or missing data synthesized.
    The original row index and market-data values are preserved.
    """
    if not isinstance(period, ResearchPeriod):
        raise ValueError("period must be a ResearchPeriod.")
    overlaps_final = period.start < FINAL_OOS.end and period.end > FINAL_OOS.start
    if overlaps_final and confirm_final_oos is not True:
        raise PermissionError(
            "Final OOS is intentionally protected from accidental research use. "
            "Use unlock_final_oos(df, confirm=True), or explicitly pass "
            "confirm_final_oos=True to slice_period for an overlapping period."
        )
    data = validate_ohlcv(df)
    selected = data.loc[
        (data["timestamp"] >= period.start) & (data["timestamp"] < period.end)
    ].copy()
    return validate_ohlcv(selected)


def get_development_data(df: pd.DataFrame) -> pd.DataFrame:
    """Return only the authoritative Development / IS period."""
    return slice_period(df, DEVELOPMENT)


def get_validation_data(df: pd.DataFrame) -> pd.DataFrame:
    """Return only the authoritative Validation OOS period."""
    return slice_period(df, VALIDATION_OOS)


def unlock_final_oos(df: pd.DataFrame, *, confirm: bool = False) -> pd.DataFrame:
    """Return Final OOS only with literal confirm=True; otherwise refuse access."""
    return slice_period(df, FINAL_OOS, confirm_final_oos=confirm)
