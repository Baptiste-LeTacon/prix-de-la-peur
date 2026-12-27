# Protocol, written before seeing the results

This file was committed to the git history before the first gain or premium was computed. Its
purpose is to avoid picking, after the fact, the setting that gives the best-looking result. Every
deviation is noted at the end.

*Translated from French on 23 December 2026, after the results, with no change to the rules. The
version committed beforehand is
[in the git history](https://github.com/Baptiste-LeTacon/prix-de-la-peur/commit/64e310a).*

## Questions

An option is an insurance policy: its price contains the risk the market expects to see, plus what
people are willing to pay to stop being afraid. The aim is to measure that extra, then to find out
who collects it and what they risk.

1. Does the volatility announced by options exceed the one that follows?
2. Is this extra still there after real costs, for someone who sells the option and hedges every
   day?
3. Does the fear of a fall cost more than the hope of a rise?
4. Do options know something that past prices do not say?
5. Does the gain survive if the seller also buys protection against a crash?

## What is already known

These questions have been studied for twenty years. Carr and Wu (2009), Bakshi and Kapadia (2003)
and Coval and Shumway (2001) find a positive premium on US indices. While looking for data, we also
read the summary of a study published on GitHub (`options-lab`), which finds an average premium of
2.7 points on the VIX since 1990. A positive result on questions 1 and 3 would therefore not be a
discovery. The interest lies in questions 2, 4 and 5, and in measuring the risk.

Before writing this protocol, only these checks were made on the option data: number of rows, missing
prices, width of the spreads, and agreement between the index price and the one deduced from put-call
parity. No gain and no premium was computed.

## Data

| Source | Period | Role |
|---|---|---|
| SPY option chains, bid and ask prices at 4 pm | 2008 to December 2025 | main tests |
| Same data for QQQ and IWM | 2011 and 2008 to December 2025 | replication |
| VIX and other Cboe volatility indices (Yahoo Finance) | 1990 to December 2026 | long history, other markets |
| Prices and dividends of SPY, QQQ, IWM; 3-month Treasury bill rate | 1993 to 2026 | actual risk, hedging, financing |

QQQ and IWM move with SPY: they check that the result does not depend on a single product, but they
are not independent evidence.

## Trade calendar

One trade per month, with no overlap. We enter at the close of the day the previous monthly expiry
falls (third Friday), on the option that expires on the following third Friday, and hold to the end.
Each trade lasts 28 or 35 days. If the Friday is a holiday, the session before is used.

## Choice of options

- A quote is valid if the bid is positive and below the ask.
- The forward price comes from put-call parity at strikes close to the spot price.
- We recompute implied volatility and delta ourselves (Black model), on out-of-the-money options.
  Those in the file are only used as a check.
- **Straddle**: call and put at the strike closest to the forward price.
- **25-delta put and call**: the delta closest to 0.25, accepted between 0.20 and 0.30.
- **10-delta wings**: the delta closest to 0.10, accepted between 0.05 and 0.15.
- A trade with a missing leg is discarded and counted.

## Hedging and costs

The share hedge is reset at every close with our delta. The gain is counted above the risk-free
rate: the premium received is invested, the shares are financed, dividends are paid. At expiry, the
option is worth its intrinsic value.

Costs: we sell at the quoted bid and buy at the quoted ask, $0.65 per contract, 1 basis point on
every share traded.

## Five main tests, all on SPY

1. **The premium exists.** Implied variance of the whole strip of options (VIX formula) up to
   expiry, minus realised variance up to the same expiry, divided by twice the implied volatility.
   The unit is the volatility point.
2. **It can be harvested.** Mean gain of the seller of a hedged straddle, after costs, in % of the
   amount covered.
3. **The downside costs more.** Gain of the seller of the 25-delta put minus gain of the seller of
   the 25-delta call, both hedged, at mid prices, per unit of vega.
4. **Options know more.** Forecast of the variance up to expiry: the VIX against a HAR model fed only
   with past prices. Both are recalibrated every month on past data only, in logarithms. QLIKE loss,
   Diebold and Mariano test.
5. **The gain survives insurance.** Same straddle sale, with both 10-delta wings bought, hedged,
   after costs, in % of the amount covered.

Newey-West standard errors with 3 lags, two-sided tests, Holm correction over the five. A block
bootstrap interval (10,000 draws, blocks of 6 months on average) goes with each mean, because the
gains of an option seller are highly asymmetric.

**Decision rule.** The answer is "yes" if the test is significant at 5% after Holm, with the expected
sign, and if the sign is the same over 2008-2016 and over 2017-2025. For tests 1, 2, 3 and 5, we
state whether QQQ and IWM give the same sign and whether they are significant. Otherwise, the answer
is "not shown" and we give the smallest effect the study could have seen.

## Checks of the machinery, before the results

- The VIX rebuilt from our options is compared with the official VIX, every day.
- The hedging engine is tried on simulated markets where the answer is known: no gain when the
  volatility sold is the true one, a known gain when it is overpriced.

## Secondary analyses, reported whatever the result

- Probability of a fall read from the options against the actual frequency, with the history of the
  S&P 500 since 1928 as a second reference.
- Premium by strike and by duration (one week, one month, three months).
- Selling only if the VIX exceeds the HAR model's forecast; selling only if the VIX is below the
  three-month VIX. No other rule, no optimised threshold.
- Position size: growth, worst loss and ruin as a function of leverage.
- The worst months, day by day.
- Other markets: Nasdaq, Dow Jones, gold, oil, bonds, five large stocks.
- 1990-2007 and 2026, periods outside our option data, with the official VIX.
- Robustness: hedge made one day later, costs doubled, weekly entry, without October 2008 and March
  2020.

## Deviations from the protocol

1. **Strikes not listed that day.** The first rebuilt VIX was 20 points away from the official one on
   crash days: a strike added to the listing later was treated as an option without a buyer and cut
   the strip too early. Fixed before any premium was computed.
2. **Central strike.** After the first run, test 1 covered only 160 months out of 214, because the
   central strike chosen was sometimes not listed. We now take the highest listed strike below the
   forward price. The test goes up to 213 months and the premium from +1.4 to +1.7 points; the answer
   is still "not shown". The other four tests do not change.
3. **One missing month.** On 17 September 2021, the bid prices in the file exceed the ask prices. The
   validity rule removes that month from tests 1, 2, 3 and 5. The 10- and 25-delta calls are also
   missing for the July 2014 trade (tests 3 and 5).
