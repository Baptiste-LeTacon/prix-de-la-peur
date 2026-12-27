# prix-de-la-peur

**Options announce a risk. Is the risk that follows as large? And if fear is overpriced, can
you make money by selling it?**
(*Le prix de la peur* is French for "the price of fear".)

The answer from 18 years of US options (29 million quotes on SPY, QQQ and IWM, within 100 days of
expiry, from 2008 to 2025): **fear is overpriced in 85 months out of 100, but the other months are
very expensive.** The seller's gain survives costs. It does not clearly survive buying insurance
against a crash: it is mostly the wage of whoever carries that risk.

![Monthly gain of a variance seller](docs/img/months.png)

*Each bar is one month: volatility announced by the options minus realised volatility. The
ordinary month earns 4 points. March 2020 costs 208.*

The [interactive report](docs/index.html) (download it, then open it in a browser) lets you read
every month and choose the size of the position.

## The five tests

The [protocol](docs/PROTOCOL.md) was written and committed before the first gain was computed.

| Question | Result on SPY | 95% interval | *p* after Holm | Answer |
|---|---|---|---|---|
| Is the gain still there after costs? | +0.25% per month | +0.08 to +0.43 | 0.019 | **yes** |
| And with insurance against a crash? | +0.08% per month | −0.06 to +0.21 | 0.46 | not shown |
| Does announced volatility exceed realised volatility? | +1.7 points | −0.7 to +3.5 | 0.45 | not shown |
| Does the downside cost more than the upside? | −0.9 points | −1.6 to −0.2 | 0.16 | not shown |
| Does the VIX forecast better than past prices? | error 0.425 against 0.429 | | 0.89 | not shown |

Gains are in % of the amount covered, above the risk-free rate.

**The "yes" has three limits.** The gain looks smaller in recent years: +0.38% per month up to 2016,
+0.12% afterwards, which is not significant on its own. The drop itself is not shown either
(*t* = −1.5): it could still be chance. About 40% of it comes from the fact that
the stock market rose over the period. It is also found on small companies (IWM, *t* = 3.7), but
not on the Nasdaq (QQQ, *t* = 0.5).

**Why the third question stays open.** A few months weigh more than all the others. More history
is needed: with the official VIX since 1990, the average premium is 2.9 points (*t* = 5.0). It is
also found on gold, oil and bonds.

## What an oversized position costs

![Capital of a seller of fear, with and without insurance](docs/img/capital.png)

*€100 in 2008, covering five times the capital every month, costs included. Logarithmic scale.*

A broker requires a margin deposit and closes the position when the capital no longer covers it.
Yearly growth, with the number of forced closures out of 213 sales in brackets:

| Size | No broker | Worst fall | Minimal requirement | Strict requirement |
|---|---|---|---|---|
| 1 times the capital | 3.0% | −10% | 3.0% (0) | 3.0% (0) |
| 3 times | 8.7% | −27% | 8.7% (0) | 8.7% (0) |
| 5 times | 13.9% | −42% | 13.9% (0) | 2.7% (165) |
| 10 times | 23.5% | −70% | 12.0% (67) | −3.4% (211) |
| 15 times | 24.5% | −89% | −13.7% (164) | −10.7% (213) |

The minimal requirement replays shocks of −8% to +6% on the price, the strict one −15% to +15%.
These are the rules published by Interactive Brokers and Schwab.

**Forced closure costs more than it protects.** At ten times the capital, waiting for expiry would
have been better in 84% of cases. The broker buys back before the last days, when there is still
premium left to collect.

## A hedge that corrects the hidden bet on the stock market

Volatility rises when the stock market falls, and the usual hedge ignores this. The seller is
therefore left with a bet on rising prices. The minimum variance delta (Hull and White, 2017)
learns this link from the previous 36 months. A [second protocol](docs/PROTOCOL_2.md) was committed
before the calculations.

| 201 sales since 2009 | Usual | Corrected | *p* after Holm |
|---|---|---|---|
| Gain when the stock market rises by 1% | +0.09% | +0.03% | < 0.001 |
| Mean gain per month, after costs | +0.27% | +0.18% | 0.027 |
| Daily risk (sum of squares) | | −1% | 0.84 |

The bet almost disappears and two thirds of the gain remain. But the risk does not fall, although
our rule required it before drawing a conclusion: the correction goes wrong during strong rebounds,
as in March 2020. And since 2017, only 0.05% per month is left.

## How it works

1. **Read the prices.** The forward price comes from put-call parity. Implied volatility and delta
   are recomputed with the Black model.
2. **Measure the announced risk.** The VIX formula, applied to the whole strip of options up to
   expiry, then compared with the volatility realised up to that same expiry.
3. **Sell and hedge.** Each month, sell a call and a put at the quoted bid, hedge with shares at
   every close, with dividends, financing and commissions.
4. **Test.** One trade per month with no overlap, Newey-West errors, block bootstrap, Holm
   correction over the five tests.

## Why trust these numbers

- **The VIX recomputed** from our options has a 0.997 correlation with the official VIX over 4,512
  days, with a median gap of 0.3 points. This check revealed a coding error that wiped out 20
  points on crash days.
- **Simulated markets** where the answer is known: no gain when volatility is sold at its fair
  price, 5 points when it is sold 5 points too high.
- **A second calculation** (`studies/cross_check.py`), without the project's engine, gives the same
  monthly gains with a 0.98 correlation. The deltas supplied with the data, on the other hand, are
  wrong in some months of 2009.

## Secondary analyses

- **Picking your months helps little.** Selling only when the VIX exceeds the model's forecast keeps
  183 months out of 213 and reduces the worst fall from 9.9 to 7.2 points, but the difference
  between months kept and months avoided is not clear. Waiting for the VIX to drop back below the
  three-month VIX misses the best-paid months, just after a crash.
- **One week is not enough to pay the costs.** At seven days, the gain is 0.07% before costs and
  0.03% after, not significant.
- **Probability of a fall.** Options price a fall of more than 10% as if it happened 4.8% of the
  time. It happened 6 times out of 214, or 2.8%. The gap is not proven (*t* = 1.8).
- **Robustness.** The main gain stays significant with doubled costs, a hedge made one day later or
  a sale every Friday.

## Limits

- **Free data.** The option chains come from a public mirror of Philipp Dubach's dataset, whose
  primary source is not established. They are not copied here.
- **A passive seller.** It never reduces its position before the broker closes it. Requirements are
  computed at constant volatility; a real broker may ask for more in a crisis.
- **No early exercise**, although ETF options allow it.
- **Few crashes.** Everything about the extremes rests on a few months.
- **One hedge per day**, at the close. A professional also hedges during the day.

## Reproduce

```bash
pip install -e ".[dev,figures]"
pytest
python studies/run.py            # about 5 min, downloads 1.6 GB of options
python studies/run_margin.py     # corrected hedge and margin deposit, 2 min
python studies/cross_check.py
python studies/figures.py
python studies/build_report.py
```

The month-by-month trades are in `studies/results/`: `python studies/run.py --summary` recomputes
the statistics without downloading the options.

| File | Role |
|---|---|
| `data.py`, `calendars.py`, `book.py` | read and organise the quotes |
| `black.py`, `smile.py`, `strip.py` | prices, volatility, probabilities, VIX formula |
| `hedge.py` | sell, hedge, count the costs |
| `tilt.py`, `account.py` | correct the hedge, simulate the broker |
| `forecast.py`, `stats.py` | forecast variance, test |
| `simulate.py` | artificial markets to check the engine |

To understand each concept and prepare for an interview: [docs/GUIDE.md](docs/GUIDE.md).

## Sources

Options: [mirror of P. Dubach's dataset](https://github.com/anahatsingh-ui/options-dataset-hist)
(MIT licence). Cboe indices and prices: Yahoo Finance. Method: Carr and Wu (2009), *Variance Risk
Premiums*; Bakshi and Kapadia (2003), *Delta-Hedged Gains and the Negative Market Volatility Risk
Premium*; Corsi (2009) for the HAR model; Hull and White (2017), *Optimal Delta Hedging for
Options*.

A learning project developed with Claude, not investment advice.
