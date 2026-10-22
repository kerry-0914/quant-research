"""Completed UTC aggregates of a complete validated 15-minute source."""
import pandas as pd

from .access import ValidatedBars, _minutes, _utc, validate_bars


def completed_bars(base: ValidatedBars, minutes: int, as_of: pd.Timestamp) -> ValidatedBars:
    """Return only full groups available by as_of; no fill, repair or early close.

    Source request/identity persist. The returned frame may be empty or have
    shorter coverage; available_at is separate from canonical OHLCV columns.
    Call with the original complete base, not an already trimmed result.
    """
    if not isinstance(base, ValidatedBars) or base.interval_minutes != 15:
        raise ValueError("A complete validated 15-minute base is required")
    _minutes(minutes)
    _utc(as_of)
    frame = base.frame
    validate_bars(frame, base.spec)  # also detect tampering with private internals
    eligible = frame.loc[frame.timestamp + pd.Timedelta(minutes=15) <= as_of]
    rows = []
    omissions = []
    for opening, group in eligible.groupby(eligible.timestamp.dt.floor(f"{minutes}min"), sort=True):
        completion = opening + pd.Timedelta(minutes=minutes)
        expected = pd.date_range(opening, periods=minutes//15, freq="15min")
        if not pd.DatetimeIndex(group.timestamp).equals(expected):
            omissions.append({"open": opening.isoformat(), "reason": "partial_leading" if opening < base.spec.start_inclusive else "partial_trailing"})
            continue
        if completion > as_of:
            omissions.append({"open": opening.isoformat(), "reason": "not_yet_available"})
            continue
        rows.append(dict(timestamp=opening, open=group.open.iloc[0], high=group.high.max(),
                         low=group.low.min(), close=group.close.iloc[-1], volume=group.volume.sum()))
    result = pd.DataFrame(rows) if rows else frame.iloc[:0].copy()
    quality = base.quality
    quality["resampling"] = {"minutes": minutes, "as_of": as_of.isoformat(),
                             "origin": "UTC midnight", "closed": "left", "label": "left",
                             "omitted_groups": omissions, "unavailable_base_rows": len(frame)-len(eligible)}
    return ValidatedBars(result, base.spec, interval_minutes=minutes,
                         source_identity=base.source_identity,
                         lineage=base.lineage+(f"completed_bars:{minutes}min:left:UTC-midnight:as_of={as_of.isoformat()}",),
                         quality=quality)
