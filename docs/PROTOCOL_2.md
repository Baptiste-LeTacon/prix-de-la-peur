# Second protocol: hedging and margin deposit

Written after the first study, but before any calculation for these two additions. The gains with the
first hedge are therefore already known. Those with the new hedge, and the effect of the margin
deposit, are not. The data, the calendar, the options and the costs do not change
([first protocol](PROTOCOL.md)).

*Translated from French on 23 December 2026, after the results, with no change to the rules. The
version committed beforehand is
[in the git history](https://github.com/Baptiste-LeTacon/prix-de-la-peur/commit/f07b260).*

## A. A hedge that follows the link between price and volatility

**The problem.** The Black delta assumes that volatility does not move when the price moves. In fact
it rises when the stock market falls. The seller therefore keeps an exposure to the market.

**The main correction: the minimum variance delta** (Hull and White, 2017).

corrected delta = Black delta + vega / (S √T) × (a + b δ + c δ²)

where δ is the Black delta. The numbers a, b and c are estimated on all SPY options from 14 to 100
days and with a delta between 0.05 and 0.95, from their day-to-day changes. For each sale, only the
previous 36 months are used, with at least 12 months. Sales therefore start in January 2009, and the
comparison covers the same months for both hedges.

**A second correction, with no estimation**: we assume that volatility follows the slope of the smile
at the strike, as in a local volatility model. It covers the whole period and serves as a check.

**Three tests, on SPY**, with the same standard errors and a Holm correction over the three:

1. **Less risk.** The squared daily gain, summed by month, is smaller with the minimum variance
   delta.
2. **Less market.** The sensitivity of the monthly gain to the market return, in absolute value, goes
   down. We test the slope of the difference between the two gains on the return.
3. **The gain stays.** The seller's mean gain, after costs, is still positive.

If tests 1 and 3 pass, we will say that the gain does not come only from the rise of the stock market.
If test 3 fails, we will say that it is not shown once the hedge is improved. QQQ and IWM are reported
with their own coefficients. The version insured against a crash is reported too.

## B. The margin deposit

**The rule.** The broker replays the position under a series of price shocks and requires the worst
loss. Two real requirements are compared:

- **minimal**: from −8% to +6%, ten points, at least $0.375 per share covered and per option sold.
  This is the rule published by
  [Interactive Brokers](https://www.interactivebrokers.com/en/trading/marginRequirements/marginPortfolio.php)
  for the large indices;
- **strict**: from −15% to +15%, as at
  [Schwab](https://www.schwab.com/learn/story/portfolio-margin-vs-regulation-t-margin).

Volatility is held constant in the shocks. Some brokers also move it, which would require more.

**What happens.** Every day, at the close, the remaining capital is compared with the requirement. If
it is smaller, the broker closes at once, without delay: the options are bought back at that day's
quoted ask, and we wait for the next monthly sale. At entry, 110% of the requirement is needed.
Otherwise, the size is reduced to what fits.

**What is reported**, for sizes from 1 to 20 times the capital, with and without insurance: growth,
worst fall, number of forced closures, and the largest size allowed. To know whether forced closure
helps or harms, we compare, for each position closed, the loss at the time of closing with the one we
would have had by waiting for expiry. There will be few cases: no test is planned, only the full list.

The hedge used is the one from the first study, then the minimum variance delta as a check.

## Checks before the results

- On a simulated market where volatility follows the price, the right correction must reduce the
  risk. Without that link, a zero correction must give back exactly the old result.
- The requirement computed for an unhedged straddle must match the calculation by hand.

## Deviations from the protocol

1. **A detail on the estimation.** To estimate a, b and c, we keep only the part of the option's move
   that Black does not explain with the previous day's volatility. The passage of time and curvature
   (gamma) are therefore removed before the regression. Chosen while writing the code, before any
   result.
2. **Conclusion of part A.** Tests 2 and 3 pass, test 1 fails. The rule required tests 1 and 3: we
   therefore do not say that the gain is shown to be independent of the stock market.
