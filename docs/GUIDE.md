# Understanding and defending the project

## In one minute

> "An option is an insurance policy. I wanted to know whether that insurance is sold too dear, and
> who benefits. Over 18 years of S&P 500 options, announced volatility exceeds realised volatility
> in 85 months out of 100. A seller who hedges every day earns 0.25% of the amount covered per
> month after costs. But if they insure themselves against a crash, less than a third of the gain is
> left, and what remains is no longer significant. My conclusion is that the premium mostly pays
> for crash risk."

## The concepts, in order

**Volatility.** The typical size of price moves, expressed per year. To convert to one day, divide
by √252, about 16: a volatility of 20% gives days of about 1.3%.

**Implied volatility.** The price of an option depends on the spot price, the strike, the time left,
the interest rate and volatility. Only volatility cannot be observed. So we look for the one that
gives back the market price. It is a way of expressing a price, not a pure forecast.

**Realised volatility.** The one that happened: square root of the sum of squared daily returns,
expressed per year.

**Volatility premium.** Implied minus realised. It is measured in variance, because variance is what
a portfolio of options can replicate, then divided by twice the implied volatility to get back to
volatility points.

**The VIX.** It does not come from a single option but from the whole strip of strikes, weighted by
1/K². This weighting gives a portfolio whose gain depends on variance and hardly at all on the price
level.

**Delta and hedging.** Delta says how much the option moves when the share moves by $1. By holding
the opposite in shares, the seller cancels the effect of direction. What is left is a bet on the
size of the moves.

**Where the gain comes from.** For an option sold and hedged, one day's gain is about
½ Γ S² (σ² Δt − r²). The first term is the rent collected, the second the cost of the day's move.
Gamma Γ is highest near the strike: once the price is far away, the option no longer reacts.

**Risk-neutral probability.** The slope of the put price across strikes gives the probability of
ending below that strike, as the market pays for it. It is inflated by risk aversion.

## Likely interview questions

**March 2020 costs the variance seller 208 points, but the straddle seller only 3.3%. Why?** The
straddle loses its gamma when the price moves away from the strike: after the fall, it hardly reacts
to moves any more. Variance adds up every move, wherever the price is. That is also why the
straddle's worst month is April 2025: the fall happened near the strike, within a few sessions.

**Test 1 says "not shown" and test 2 says "yes". Is that not a contradiction?** No. They measure two
different positions. The straddle's gain varies less, because it is less exposed to extremes. For a
comparable mean, a less noisy series takes less time to prove.

**Is it easy money?** No. The gain looks like that of an insurer without reinsurance. At ten times
the capital, history gives 23% a year and a 70% fall. With a real margin deposit, growth drops to
12%, or turns negative with a strict broker.

**How does the broker compute the margin deposit?** It replays the position under a series of price
shocks and requires enough capital to pay for the worst loss. Near expiry, the requirement can rise
even without a crash: the position becomes very sensitive to a shock around the strike.

**Does forced closure protect the seller?** Rarely here. The broker buys back before expiry, paying
the spread and giving up the remaining premium. At ten times the capital, waiting would have been
better in 84% of cases. But that is only known afterwards, and the broker is protecting itself
against the remaining cases.

**Why Newey-West?** Neighbouring months can look alike. The usual standard error assumes they are
independent and would be too optimistic.

**Why Holm?** When five questions are asked at the 5% level, there is about a 23% chance of seeing at
least one succeed by luck. Holm raises the bar.

**Why is the Black delta not perfect?** When the stock market falls, volatility rises. A seller
hedged with this delta therefore still loses a little when the market falls. It shows: the gain has a
market sensitivity of 0.11, which explains about 40% of the mean.

**How did you correct it?** With Hull and White's minimum variance delta: the average effect of the
price on volatility, learned from the previous 36 months, is added to the Black delta. The
sensitivity falls from 0.09 to 0.03 since 2009, and the gain from 0.27 to 0.18% per month.

**Is it a success?** Half of one. The bet on the stock market almost disappears and the gain stays
significant. But daily risk does not fall, because the correction is an average and goes wrong during
strong rebounds. Since the rule set in advance also required less risk, I do not claim that it is
shown.

**Puts are more expensive in volatility terms. Why do they not earn the seller more?** Because falling
months are also more turbulent: 20% realised volatility in the middle of the distribution, against
12% in rising months. Part of the extra price pays for a real risk.

**What would you do with more resources?** Options on the index itself, from a professional source,
and hedging during the day. I would also study a seller who cuts the position before the broker
forces them to.

## Things to be able to do without a computer

1. VIX at 32: what is the typical daily move? *(32 / 16 = 2%)*
2. A one-month straddle is worth about 0.8 × S × σ × √T. With S = 500, σ = 20%, T = 1/12:
   *(0.8 × 500 × 0.20 × 0.289 ≈ $23)*
3. Implied 20%, realised 25%: what is the variance seller's gain?
   *((0.04 − 0.0625) / 0.40 = −5.6 points, more than the gap of 5, because variance is convex)*
4. Why does the seller win often and lose a lot? Draw the chart from the README.

## Reading the code

Start with `hedge.py` (function `run`), the heart of the project, then `strip.py`, `tilt.py` and
`account.py`, then the test `test_overpriced_options_earn_the_volatility_gap`. Try changing the
volatility sold in that test and guessing the result before running it.
