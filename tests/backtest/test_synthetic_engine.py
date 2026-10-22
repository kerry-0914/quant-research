"""Hand calculations and an independent exact-rational lot-book reference.

All prices, targets, fees and funding events are invented synthetic inputs.
No market-data paths, research modules, or external services are used.
"""

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from fractions import Fraction

import pytest

from quant_research.backtest.execution import (
    BAR, Fill, FillModel, TargetDecision, make_order, price_fill, target_quantity,
)
from quant_research.backtest.ledger import Account, FundingEvent, SyntheticEngine, apply_fill, apply_funding

T = datetime(2000, 1, 1, tzinfo=timezone.utc)


def at(index):
    return T+index*BAR


def decision(index, weight):
    return TargetDecision(at(index-1), weight)


def engine(fee=0., slip=0.):
    return SyntheticEngine(100000., FillModel(fee, slip))


def assert_identity(row):
    assert row.cash_balance == pytest.approx(100000+row.realized_pnl-row.cumulative_fees+row.cumulative_funding)
    assert row.equity == pytest.approx(row.cash_balance+row.unrealized_pnl)
    assert row.gross_notional == abs(row.signed_notional)


@pytest.mark.parametrize("weight,quantity", [(1.,1000.),(.5,500.),(-1.,-1000.),(-.5,-500.)])
def test_open_long_and_short_without_spot_cash_deduction(weight,quantity):
    e=engine()
    row=e.open(at(1),100.,decision(1,weight))
    assert row.order.quantity == row.fill.quantity == row.quantity == quantity
    assert row.entry_price == 100.
    assert row.cash_balance == row.equity == 100000.
    assert row.actual_weight == weight
    assert row.realized_pnl == row.unrealized_pnl == row.cumulative_fees == 0
    assert_identity(row)


@pytest.mark.parametrize("start,end,order_qty", [(.5,0.,-500.),(-.5,0.,500.),(.5,-.5,-1000.),(-.5,.5,1000.),(.25,.75,500.),(.75,.25,-500.),(-.25,-.75,-500.),(-.75,-.25,500.)])
def test_closes_reversals_increases_and_reductions(start,end,order_qty):
    e=engine()
    e.open(at(1),100.,decision(1,start))
    row=e.open(at(2),100.,decision(2,end))
    assert row.order.quantity == row.fill.quantity == order_qty
    assert row.quantity == end*1000
    assert row.entry_price == (0 if end==0 else 100)
    assert row.equity == 100000
    assert_identity(row)


@pytest.mark.parametrize("weight,mark,pnl", [(1,110,10000),(1,90,-10000),(-1,110,-10000),(-1,90,10000)])
def test_long_short_mark_moves_and_realization(weight,mark,pnl):
    e=engine()
    e.open(at(1),100.,decision(1,weight))
    row=e.open(at(2),mark)
    assert row.realized_pnl==0 and row.unrealized_pnl==pnl
    assert row.equity==100000+pnl
    assert row.cash_balance==100000
    flat=e.open(at(3),mark,decision(3,0))
    assert flat.quantity==0 and flat.entry_price==0 and flat.unrealized_pnl==0
    assert flat.realized_pnl==pnl and flat.cash_balance==flat.equity==100000+pnl


def test_reversal_marks_closes_then_opens_and_sizes_at_execution_price():
    e=engine()
    e.open(at(1),100.,decision(1,.5))  # +500
    row=e.open(at(2),125.,decision(2,-1.))
    # Gap gains 12500; pre-trade equity=112500; desired short=900 BTC.
    assert row.pre_trade_equity==112500
    assert row.order.target_qty==-900 and row.order.quantity==-1400
    assert row.quantity==-900 and row.entry_price==125
    assert row.realized_pnl==12500 and row.unrealized_pnl==0
    assert row.equity==112500
    later=e.open(at(3),120.)
    assert later.unrealized_pnl==4500 and later.equity==117000


def test_unchanged_target_noop_and_equity_price_rebalancing():
    e=engine()
    e.open(at(1),100.,decision(1,.5))
    noop=e.open(at(2),100.,decision(2,.5))
    assert noop.status=="no_op" and noop.order is None and noop.fill is None
    assert noop.cumulative_fees==0
    # Same target need not mean same quantity: now E=112500, price=125.
    resized=e.open(at(3),125.,decision(3,.5))
    assert resized.order.target_qty==450 and resized.order.quantity==-50
    assert resized.quantity==450


def test_costs_hand_worked_round_trip_no_slippage_double_count():
    e=engine(fee=.001,slip=100.)  # synthetic 0.1% fee and 1% adverse price
    bought=e.open(at(1),100.,decision(1,.5))
    assert bought.quantity==500 and bought.fill.price==101.
    assert bought.cumulative_fees==pytest.approx(50.5)
    assert bought.cumulative_slippage==pytest.approx(500)
    assert bought.cash_balance==pytest.approx(99949.5)
    assert bought.unrealized_pnl==-500
    assert bought.equity==pytest.approx(99449.5)
    moved=e.open(at(2),110.)
    assert moved.unrealized_pnl==4500
    assert moved.equity==pytest.approx(104449.5)
    assert moved.cumulative_fees==bought.cumulative_fees
    sold=e.open(at(3),110.,decision(3,0))
    assert sold.fill.price==pytest.approx(108.9)
    assert sold.fill.fee==pytest.approx(54.45)
    assert sold.realized_pnl==pytest.approx(3950)
    assert sold.cumulative_fees==pytest.approx(104.95)
    assert sold.cumulative_slippage==pytest.approx(1050)
    assert sold.cash_balance==sold.equity==pytest.approx(103845.05)
    assert_identity(sold)


def test_sell_slippage_and_fee_on_entire_reversal_notional():
    e=engine(fee=.001,slip=100)
    short=e.open(at(1),100.,decision(1,-.5))
    assert short.fill.price==99
    assert short.fill.fee==49.5
    assert short.cumulative_slippage==500
    assert short.unrealized_pnl==-500
    e2=engine(fee=.001)
    e2.open(at(1),100.,decision(1,.5))  # fee 50 -> E 99950
    reverse=e2.open(at(2),100.,decision(2,-.5))
    assert reverse.order.quantity==pytest.approx(-999.75)
    assert reverse.fill.fee==pytest.approx(99.975)
    assert reverse.cumulative_fees==pytest.approx(149.975)


def test_zero_quantity_has_no_fill_or_fee_even_with_nonzero_rate():
    e=engine(fee=.1)
    row=e.open(at(1),100.,decision(1,0.))
    assert row.status=="no_op" and row.fill is None and row.cumulative_fees==0
    e.open(at(2),100.,decision(2,.5)) # 500 BTC, fee 5000, E95000
    row=e.open(at(3),95.,decision(3,500*95/92500))
    assert row.order is None and row.fill is None
    assert row.cumulative_fees==5000


@pytest.mark.parametrize("missing", [None,float('nan')])
def test_missing_preserves_holdings_but_zero_explicitly_closes(missing):
    e=engine()
    e.open(at(1),100.,decision(1,.5))
    row=e.open(at(2),120.,decision(2,missing))
    assert row.target_weight is None and row.quantity==500 and row.order is None
    assert row.equity==110000
    zero=e.open(at(3),120.,decision(3,0))
    assert zero.target_weight==0 and zero.quantity==0 and zero.fill.quantity==-500


def test_partial_and_unfilled_remainders_cancelled_actual_holdings_only():
    e=engine(fee=.001)
    row=e.open(at(1),100.,decision(1,1.),fill_fraction=.25)
    assert row.status=="partial_cancelled"
    assert row.quantity==250 and row.fill.fee==25
    assert row.cancelled_quantity==750
    row=e.open(at(2),100.,decision(2,-1.),fill_fraction=.1)
    # New desired=-999.75; delta=-1249.75. Only 124.975 closes, no short yet.
    assert row.fill.quantity==pytest.approx(-124.975)
    assert row.quantity==pytest.approx(125.025) and row.entry_price==100
    before=e.account
    row=e.open(at(3),100.,decision(3,0),fill_fraction=0.)
    assert row.status=="unfilled_cancelled" and row.fill is None
    assert row.cancelled_quantity==pytest.approx(-125.025)
    assert e.account==before


def test_multiple_funding_events_use_old_position_before_reversal():
    e=engine()
    e.open(at(1),100.,decision(1,.5))
    events=(FundingEvent('a',at(1)+timedelta(minutes=5),-.01),FundingEvent('b',at(2),-.02))
    row=e.open(at(2),100.,decision(2,-.5),funding_events=events)
    assert [p.held_quantity for p in row.funding_postings]==[500,500]
    assert [p.cash_flow for p in row.funding_postings]==[-5,-10]
    assert row.pre_trade_equity==99985 and row.quantity==pytest.approx(-499.925)
    assert row.cumulative_funding==-15 and row.cumulative_fees==0
    row=e.open(at(3),100.,funding_events=(FundingEvent('c',at(3),-.02),))
    assert row.funding_postings[0].cash_flow==pytest.approx(9.9985)
    assert row.equity==pytest.approx(99994.9985)
    assert_identity(row)


def test_funding_when_flat_zero_and_no_events_are_distinct():
    e=engine()
    row=e.open(at(1),100.,decision(1,1),funding_events=(FundingEvent('flat',at(1),-10.),))
    assert row.funding_postings[0].cash_flow==0 and row.cumulative_funding==0
    row=e.open(at(2),100.)
    assert row.funding_postings==() and row.cumulative_funding==0
    row=e.open(at(3),100.,funding_events=(FundingEvent('explicit-zero',at(3),0.),))
    assert len(row.funding_postings)==1 and row.cumulative_funding==0


def test_duplicate_invalid_and_out_of_order_funding_is_transactional():
    e=engine()
    e.open(at(1),100.,decision(1,1))
    e.open(at(2),100.,funding_events=(FundingEvent('once',at(2),-.1),))
    before=e.account,e.rows
    bad_batches=[(FundingEvent('once',at(3),-.1),),
                 (FundingEvent('x',at(3),-.1),FundingEvent('x',at(3),-.1)),
                 (FundingEvent('early',at(2),-.1),),
                 (FundingEvent('future',at(4),-.1),),
                 (FundingEvent('later',at(3),-.1),FundingEvent('earlier',at(2)+timedelta(minutes=5),-.1))]
    for batch in bad_batches:
        with pytest.raises(ValueError):
            e.open(at(3),100.,funding_events=batch)
        assert (e.account,e.rows)==before
    row=e.open(at(3),100.,funding_events=(FundingEvent('x',at(3),-.1),))
    assert row.cumulative_funding==-200


@pytest.mark.parametrize("weight", [-1.01,1.01,float('inf'),float('-inf'),True,'bad'])
def test_invalid_targets(weight):
    with pytest.raises(ValueError):
        decision(1,weight)


@pytest.mark.parametrize("price", [0.,-1.,float('nan'),float('inf'),float('-inf'),None,True])
def test_invalid_price_no_state_change(price):
    e=engine()
    with pytest.raises(ValueError):
        e.open(at(1),price,decision(1,.5))
    assert e.rows==() and e.account==Account(100000.)


@pytest.mark.parametrize("initial", [0.,-1.,float('nan'),float('inf')])
def test_invalid_initial_capital(initial):
    with pytest.raises(ValueError):
        SyntheticEngine(initial,FillModel(0,0))


@pytest.mark.parametrize("fee,slip", [(-.1,0),(float('nan'),0),(0,-1),(0,10000),(0,float('inf'))])
def test_invalid_fill_configuration(fee,slip):
    with pytest.raises(ValueError):
        FillModel(fee,slip)


def test_configurable_initial_capital():
    e=SyntheticEngine(25000,FillModel(0,0))
    row=e.open(at(1),100,decision(1,.5))
    assert row.quantity==125 and row.equity==25000


@pytest.mark.parametrize("price,expected_equity", [(200,0),(250,-50000)])
def test_nonpositive_equity_halts_without_invented_liquidation(price,expected_equity):
    e=engine()
    e.open(at(1),100.,decision(1,-1))
    row=e.open(at(2),price,decision(2,0))
    assert row.equity==expected_equity and row.halted and row.actual_weight is None
    assert row.quantity==-1000 and row.fill is None and row.order is None
    later=e.open(at(3),100.,decision(3,0))
    assert later.equity==100000 and later.halted and later.quantity==-1000
    assert later.fill is None # halt is latched even if marks recover


def test_funding_and_fees_can_halt_equity():
    e=engine()
    e.open(at(1),100.,decision(1,1))
    row=e.open(at(2),100.,decision(2,1),funding_events=(FundingEvent('loss',at(2),-101),))
    assert row.equity==-1000 and row.fill is None and row.halted
    expensive=engine(fee=2.) # synthetic insolvency stress, not a market fee
    row=expensive.open(at(1),100.,decision(1,1))
    assert row.fill is not None and row.equity==-100000 and row.halted


def test_decision_availability_close_then_next_open_no_earlier_fill():
    target=decision(1,.5)
    assert target.signal_bar_open==T and target.available_at==at(1)
    e=engine()
    for timestamp in [T,at(2)]:
        with pytest.raises(ValueError,match="next open"):
            e.open(timestamp,90.,target)
        assert e.rows==()
    row=e.open(at(1),125.,target)
    assert row.quantity==400 # execution reference=125, never the hypothetical earlier 90
    assert row.signal_bar_open<row.decision_available_at==row.timestamp
    assert row.order.decision.available_at==row.fill.timestamp
    with pytest.raises(ValueError,match="strictly increase"):
        e.open(at(1),125.,target)


@pytest.mark.parametrize("timestamp", [datetime(2000,1,1),T+timedelta(minutes=1),T+timedelta(seconds=1)])
def test_bad_signal_timestamps(timestamp):
    with pytest.raises(ValueError):
        TargetDecision(timestamp,0.)


def test_account_and_rows_immutable_and_repeated_runs_identical():
    def run():
        e=engine(.001,5.)
        e.open(at(1),100.,decision(1,.5))
        e.open(at(2),110.,decision(2,-.2),funding_events=(FundingEvent('f',at(2),-.01),),fill_fraction=.7)
        e.open(at(3),105.,decision(3,0.))
        return e
    a,b=run(),run()
    assert a.rows==b.rows and a.account==b.account
    with pytest.raises(FrozenInstanceError):
        a.account.quantity=0
    for row in a.rows:
        assert_identity(row)


def test_independent_rational_lot_book_and_cash_flow_conservation():
    # Reference keeps individual lots and closes each proportionally. It does
    # not use the engine's average-cost recurrence. A separate virtual cash
    # account checks equity using signed trade cash flows plus marked inventory.
    F=lambda x:Fraction(str(x))
    lots=[]
    realized=fees=funding=Fraction(0)
    virtual_cash=F(100000)
    account=Account(100000.)
    sequence=[(2,100),(3,120),(-1,110),(-8,90),(1,105),(7,95),(-4,115)]
    for i,(qty,price) in enumerate(sequence,1):
        fee=abs(F(qty)*F(price))/1000
        fill=Fill(at(i),qty,price,price,float(fee))
        before=account
        account=apply_fill(account,fill)
        assert before is not account
        remaining=F(qty)
        if lots and lots[0][0]*remaining<0:
            total=sum(abs(q) for q,p in lots)
            closing=min(total,abs(remaining))
            proportion=closing/total
            old_sign=1 if lots[0][0]>0 else -1
            realized+=sum(q*proportion*(F(price)-p) for q,p in lots)
            lots=[(q*(1-proportion),p) for q,p in lots if q*(1-proportion)!=0]
            remaining+=old_sign*closing
        if remaining:
            lots.append((remaining,F(price)))
        fees+=fee
        virtual_cash-=F(qty)*F(price)+fee
        event=FundingEvent(str(i),at(i),-.02 if i%2 else .01)
        held=sum(q for q,p in lots)
        cash_flow=held*F(event.cash_per_signed_btc)
        funding+=cash_flow
        virtual_cash+=cash_flow
        account,posting=apply_funding(account,event)
        mark=F(price+3)
        unrealized=sum(q*(mark-p) for q,p in lots)
        reference_equity=F(100000)+realized+unrealized-fees+funding
        assert reference_equity==virtual_cash+held*mark
        assert account.realized_pnl==pytest.approx(float(realized),abs=1e-9)
        assert account.unrealized(float(mark))==pytest.approx(float(unrealized),abs=1e-9)
        assert account.fees==pytest.approx(float(fees),abs=1e-9)
        assert account.funding==pytest.approx(float(funding),abs=1e-9)
        assert account.equity(float(mark))==pytest.approx(float(reference_equity),abs=1e-9)
        assert posting.held_quantity==float(held)
    assert account.quantity==0 and account.entry_price==0


def test_pure_target_order_fill_stages():
    assert target_quantity(-.5,100000,100)==-500
    target=decision(1,-.5)
    order=make_order(target,at(1),100000,100,500)
    assert order.quantity==-1000
    fill=price_fill(order,FillModel(.001,10),fraction=.5)
    assert fill.quantity==-500 and fill.price==99.9
    assert fill.fee==pytest.approx(49.95)
    with pytest.raises(ValueError):
        target_quantity(None,100000,100)
