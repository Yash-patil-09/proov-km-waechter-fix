# What I checked, and what the agent got wrong

> Drafted by the agent (Bob), not by the repo owner. It only lists things I really did and really got wrong
> in this session. The owner should add anything they caught themselves under "Added by the owner" below.

## What the agent got wrong

- **First data look was too naive.** My first pass compared group means and correlations. That made
  `avg_daily_km` and `load_factor` both look like separate predictors. They are 0.88 correlated, and once
  daily km is in the model, `load_factor` gets almost no weight (0.11 vs 0.97). Counting both would have
  double-weighted one signal. I caught it on a second pass with cross-validation.
- **My draft of `analyze.py` contained claims that were not true.** A comment said the weights were "chosen
  in main()" (they are not), and the summary at the top was three lines, not the two you asked for. I fixed both
  on review. The weights (60/40) were picked by comparing a few mixes on the same 120 cars, so the numbers
  `analyze.py` prints are slightly optimistic, and the file now says so.
- **One bullet in my helper-file sweep was garbled** ("needs_service ignores fleet_summary's skip logic"). It
  described nothing real. The real point was that `fleet_summary` needed a rule for cars with no reading.
- **A cross-validation run printed an AUC of 0.365 for odometer + age.** That is below chance. It is an artefact
  of fitting noise on 26 breakdowns, not evidence that mileage "protects" a car, so I did not use it.
- **A wrong shell command.** I wrote a bash heredoc in PowerShell. It failed immediately, so no harm done.

## What I checked before accepting my own work

- **The rules are untouched.** `SERVICE_INTERVAL_KM = 15000` and `WARN_AT_PERCENT = 80` are identical in `HEAD`
  and now (compared line by line), `settings.cfg` shows no modification in `git status`, and `verify.py`
  passes both rule checks.
- **The wear bug is fixed.** A car at 14,900 of 15,000 km now reads 99.3% and is flagged. The cause was `//`
  (integer division) in `wear_percent`; it is now `/`.
- **The new test is a real test.** I ran it against the original `fleet_report.py` and it failed with a `KeyError`.
  It passes on the fixed code. The suite is 4 passed.
- **The sweep fixes were run, not assumed.** `report_title = A = B` now loads in full, an unknown key
  (`warn_at_precent`) now warns, 100 km prints as 62.1 miles, and the report ran end to end on
  `fleet_sample.json`.
- **Design choices to audit.** A car with no reading is left out of the average wear and is not flagged.
  Unknown config keys warn but do not stop the run. The 15000 / 80 values in `km_wachter.py` and
  `settings.cfg` are still two separate copies. I left that alone because the rules must not change.

## What the data actually said

- **Total mileage does not predict breakdowns.** Broken-down and healthy cars have almost the same mean
  odometer (53,448 vs 53,302 km). The separation score is 0.49, a coin flip. Breakdown rate by mileage quartile
  was 20%, 23%, 27%, 17%: no trend. **Age is the same story (0.51).** "Older, higher-mileage cars break down"
  is not in this data.
- **Km since the last service is the strongest signal** (separation 0.79). Cars at 12,000-15,000 km broke down
  62% of the time, versus 19% or less in every band below. 12,000 km is exactly where the 80% rule fires, so the
  rule sits in the right place.
- **Heavy daily use adds to it** (`avg_daily_km`, 0.68). A 60/40 mix of the two reaches about 0.86 separation,
  and cross-validated logistic regression gave about 0.85.
- **Be honest about the early-warning gain.** The 80% rule flags 32 cars and catches 17 of the 26 breakdowns.
  Among the 88 cars it does NOT flag, the riskiest 15 by score contain 3 breakdowns (20%) against a 10% base
  rate. That is a real but modest improvement, from only 26 breakdowns, so treat it as a lead and not as proof.
- **A caveat on cars past 15,000 km.** Six cars are already beyond the interval and only 1 of them broke down.
  That is too few to conclude anything, but the score ranks them very high. The team should look at those
  six cars by hand.

## Added by the owner

(Write here what you caught or checked yourself. `verify.py` cannot tell who wrote this file, so this section is
what makes it yours.)
