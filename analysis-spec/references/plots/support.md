# Support for strategies over time

Checks: does anyone still follow each strategy, and does the answer hang on a few people?

**Draw:** three panels over time, one line per strategy: people still following it, effective people, and the largest weight.

## Read it
1. **Left, still following:** find where each line gets low. Results after that point rest on those people only.
2. **Middle, effective people:** how far it falls below the left panel. A large drop means a few people carry heavy weights.
3. **Right, largest weight:** a jump at one interval means someone there did something their record made very unlikely.

## Size (rules of thumb, not tests)
- Effective people over 200 at every interval, largest weight under 20, nobody at the bound: no clear problem
- Under 200, or a weight over 20, or anyone at the bound: mild
- Under 50, or over 5% at the bound: serious

## Traps
- **An average weight far from the number expected** (1 divided by the share still following) means the treatment model is wrong, or some people had no choice
- **Heavy weights are a finding,** not only a nuisance: some patients are practically always treated. For them the data can't say
- Capping weights makes the plot look better and moves the estimate toward the biased one. It doesn't add people
- Events matter more than people. After the lock, count the events under each strategy

## Consequences and fixes
A shorter horizon, a grace period, a strategy that allows what people really do, or a narrower group. All but the first change the question, so decide before the lock: this plot needs no outcomes.

## The numbers beside it
Per strategy and interval: people still following, effective people (sum of weights squared, over the sum of squared weights), and the largest weight.

## Lean on
**Numbers** for how few. **Plot** for when it goes wrong, and for which strategy.
