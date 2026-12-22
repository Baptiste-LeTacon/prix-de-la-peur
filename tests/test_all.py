import numpy as np
import pandas as pd
import pytest

from prix_de_la_peur import (
    account,
    black,
    calendars,
    forecast,
    hedge,
    simulate,
    smile,
    stats,
    strip,
    tilt,
)


def test_put_call_parity_and_implied_vol_round_trip():
    strikes = np.linspace(60, 150, 40)
    for sign in (1.0, -1.0):
        value = black.price(100.0, strikes, 0.1, 0.35, sign)
        found = black.implied_vol(value, 100.0, strikes, 0.1, sign)
        seen = value > np.maximum(sign * (100 - strikes), 0) + 1e-9
        assert np.allclose(found[seen], 0.35, atol=1e-6)
    gap = black.price(100.0, strikes, 0.1, 0.35, 1.0) - black.price(100.0, strikes, 0.1, 0.35, -1.0)
    assert np.allclose(gap, 100 - strikes)


def test_implied_vol_refuses_impossible_prices():
    assert np.isnan(black.implied_vol(4.0, 105.0, 100.0, 0.1, 1.0))
    assert np.isnan(black.implied_vol(106.0, 105.0, 100.0, 0.1, 1.0))


def test_sensitivities_match_finite_differences():
    h = 1e-4
    for sign in (1.0, -1.0):
        up, down = (black.price(100 + e, 97.0, 0.2, 0.25, sign) for e in (h, -h))
        assert black.delta(100.0, 97.0, 0.2, 0.25, sign) == pytest.approx((up - down) / (2 * h))
    up, down = (black.price(100.0, 97.0, 0.2, 0.25 + e, 1.0) for e in (h, -h))
    assert black.vega(100.0, 97.0, 0.2, 0.25) == pytest.approx((up - down) / (2 * h), rel=1e-6)


def test_calendar_handles_saturday_listings_and_good_friday():
    sessions = pd.bdate_range("2014-01-01", "2014-12-31").drop(pd.Timestamp("2014-04-18"))
    assert calendars.third_friday(2014, 4) == pd.Timestamp("2014-04-18")
    pairs = calendars.monthly_cycle(sessions, "2014-01-01", "2014-12-31")
    assert (pd.Timestamp("2014-04-17"), pd.Timestamp("2014-05-16")) in pairs
    assert all(a[1] == b[0] for a, b in zip(pairs, pairs[1:], strict=False))
    assert calendars.last_session(pd.Timestamp("2014-05-17"), sessions) == pd.Timestamp(
        "2014-05-16"
    )


def test_forward_and_strip_recover_the_simulated_market():
    book, _ = simulate.market(0.2, 0.3, seed=1)
    assert np.allclose(book.forward[:-1], book.spot[:-1] * book.growth[:-1], rtol=1e-6)
    assert np.sqrt(strip.strip_variance(book, 0)) == pytest.approx(0.3, abs=0.003)


def gains(true_vol, sold_vol, trades=1500, **options):
    result = []
    for seed in range(trades):
        book, prices = simulate.market(true_vol, sold_vol, seed=seed)
        trade = hedge.run(book, 0, hedge.straddle(book, 0), prices, **options)
        result.append(trade.gross / trade.vega * 100)
    return np.array(result)


def test_fairly_priced_options_earn_nothing():
    x = gains(0.2, 0.2)
    assert abs(x.mean()) < 3 * x.std() / np.sqrt(len(x))


def test_overpriced_options_earn_the_volatility_gap():
    x = gains(0.2, 0.25)
    assert x.mean() == pytest.approx(5.0, abs=0.3)


def test_daily_gains_add_up_to_the_net_gain():
    book, prices = simulate.market(0.2, 0.25, seed=3, half_spread=0.02)
    prices.loc[prices.index[7], "dividend"] = 0.4
    for legs in (hedge.straddle(book, 0), hedge.protected_straddle(book, 0)):
        trade = hedge.run(book, 0, legs, prices)
        assert trade.daily.sum() == pytest.approx(trade.net)
        assert trade.option_cost == pytest.approx(len(legs) * (0.02 + 0.0065), rel=1e-3)


def test_unhedged_straddle_pays_premium_minus_final_move():
    book, prices = simulate.market(0.2, 0.25, seed=5, rate=0.0)
    legs = hedge.straddle(book, 0)
    trade = hedge.run(book, 0, legs, prices, hedged=False)
    move = abs(prices["close"].iloc[-1] - book.strikes[legs[0].strike])
    assert trade.gross == pytest.approx(trade.premium - move)


def test_svi_probability_matches_the_lognormal_law():
    book, _ = simulate.market(0.2, 0.3, seed=2)
    parameters, rmse = smile.fit(book, 0)
    assert rmse < 0.05
    width = 0.3 * np.sqrt(book.years[0])
    d2 = -np.log(0.9) / width - width / 2
    expected = black.ndtr(-d2)
    assert smile.probability_below(parameters, 0.9) == pytest.approx(expected, abs=0.002)


def test_forecast_never_sees_the_future():
    rng = np.random.default_rng(0)
    index = pd.bdate_range("2000-01-03", periods=900)
    returns = pd.Series(rng.normal(0, 0.01, 900), index)
    features = forecast.har_features(returns**2 + 1e-6)
    origins = index[[600, 700]]
    before = forecast.expanding_forecast(features, forecast.future_variance(returns), origins)
    changed = returns.copy()
    changed.iloc[701:] *= 10
    after = forecast.expanding_forecast(
        forecast.har_features(changed**2 + 1e-6), forecast.future_variance(changed), origins
    )
    assert np.allclose(before, after)


def test_newey_west_bootstrap_and_holm():
    rng = np.random.default_rng(1)
    x = rng.normal(size=4000)
    assert stats.newey_west_error(x, 0) == pytest.approx(x.std(ddof=1) / np.sqrt(4000))
    trending = np.convolve(x, np.ones(5) / 5, "valid")
    assert stats.newey_west_error(trending, 10) > 1.8 * stats.newey_west_error(trending, 0)
    e = stats.mean(x)
    assert e.low < e.value < e.high
    assert stats.holm({"a": 0.01, "b": 0.04, "c": 0.03}) == pytest.approx(
        {"a": 0.03, "c": 0.06, "b": 0.06}
    )


def test_strip_skips_strikes_that_were_not_listed_that_day():
    """A strike added later must not cut the strip short: that bug hid 20 points of VIX."""
    book, _ = simulate.market(0.2, 0.3, seed=1)
    full = strip.strip_variance(book, 0)
    for table in (book.bid, book.ask, book.mid):
        table[:, 0, [10, 11, 12, 30]] = np.nan
    assert strip.strip_variance(book, 0) == pytest.approx(full, rel=0.02)


def test_hedge_covers_volatility_that_follows_the_price():
    """Only the right reaction removes the leftover risk; a zero reaction changes nothing."""

    def constant(size):
        return lambda book, rows, positions, deltas, years: np.full(deltas.shape, size)

    risk = {None: 0.0, 0.0: 0.0, -1.0: 0.0}
    for seed in range(150):
        book, prices = simulate.market(0.2, 0.2, seed=seed, link=-1.0)
        legs = hedge.straddle(book, 0)
        for size in risk:
            rule = None if size is None else constant(size)
            trade = hedge.run(book, 0, legs, prices, tilt=rule)
            risk[size] += float((trade.daily**2).sum())
    assert risk[0.0] == pytest.approx(risk[None])
    assert risk[-1.0] < 0.7 * risk[None]


def test_smile_slope_reads_a_straight_smile():
    book, _ = simulate.market(0.2, 0.2, seed=1)
    book.vol = 0.2 - 0.5 * np.log(book.strikes / 100) * np.ones((len(book.days), 1))
    found = tilt.smile_slope(book, [0, 3], [30, 35], None, book.years[[0, 3]])
    assert np.allclose(found, -0.5)


def test_margin_is_the_worst_replayed_loss():
    book, prices = simulate.market(0.2, 0.25, seed=5, rate=0.0)
    legs = hedge.straddle(book, 0)
    trade = hedge.run(book, 0, legs, prices, hedged=False)
    strike, spot, years = book.strikes[legs[0].strike], book.spot[0], book.years[0]

    def worth(level):
        return sum(black.price(level, strike, years, 0.25, s) for s in (1.0, -1.0))

    expected = max(worth(spot * 0.85), worth(spot * 1.15)) - worth(spot)
    assert trade.margin["strict"].iloc[0] == pytest.approx(expected, rel=1e-4)
    assert (trade.margin["minimal"] < trade.margin["strict"]).all()


def test_broker_closes_a_position_that_is_too_large():
    days = pd.bdate_range("2020-01-03", periods=4)
    table = pd.DataFrame(
        {"gain": [0, -0.03, -0.01, 0.01], "closing": 0.001, "minimal": 0.05}, index=days
    )
    free = account.run([table], 10, None)
    assert free.capital.iloc[-1] == pytest.approx(1.1)
    watched = account.run([table], 15, "minimal")
    assert watched.closed["day"].iloc[0] == days[1]
    assert watched.capital.iloc[-1] == pytest.approx(1 - 15 * 0.031)
    assert account.run([table], 30, "minimal").reduced == 1
    assert len(account.run([table], 5, "minimal").closed) == 0
