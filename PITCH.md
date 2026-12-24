# KM-Wächter Fleet Radar

**One page that tells a fleet team which cars to send to the workshop first, catches some of the risky ones before the 80% service rule would, and turns the ranking into a booked workshop week.**

> Built on KM-Wächter, a teaching project about the fictional Vossberg Mobility. The data is synthetic, so the numbers below show how the tool behaves, not what it would earn in your fleet.

## Who it is for

- **Fleet and workshop planners** at rental, leasing, delivery and car-sharing companies. They schedule service slots and want a ranked "do these first" list instead of a flat report.
- **Fleet-software and telematics vendors** who want a maintenance-risk view they can explain to customers, not a black box.

## What it does

1. Reads a fleet table (CSV) and applies the existing service rule: a car at 80% or more of its 15,000 km interval is **Due**.
2. Adds an early-warning score from 0 to 100 built from two factors that the history showed to matter: **km since last service** and **average daily km**. A car the rule does not flag but with a score of 60 or more goes on the **Watch** list.
3. Explains every row in plain words ("11,396 km since service (76% of the interval); heavy use: 177 km/day").
4. Marks bad data instead of guessing: a car with no last-service reading is shown as "no reading" and is never flagged by mistake, and a reading that is impossible (more km since service than on the odometer) gets a warning.
5. Shows a **backtest** next to the list, so the user can see whether the score is any good on their own history.
6. **Slot Planner:** the user says how many service slots the workshop has this week and drags a slider. The riskiest flagged cars fill the slots, riskiest on Monday, spread evenly over Mon to Fri. OK cars and cars with no reading never take a slot. Next to the week, the page shows how many breakdowns the file's own history expects among the booked cars against the cars left waiting.

## What the sample data shows

| Group | Cars | Later broke down |
|---|---|---|
| Due (80% rule) | 32 | 17 (53%) |
| Watch (early warning) | 10 | 2 (20%) |
| OK | 78 | 7 (9%) |

- The 80% rule alone caught 17 of 26 breakdowns. The Watch list adds 2 more, 19 of 26 in total, from cars the rule would not have flagged.
- Watch cars broke down about **2.2 times as often** as OK cars. The price is 10 extra inspections to find those 2.
- **Total mileage and age did not predict breakdowns at all** (a coin flip). A tool that ranked by "old and high mileage" would have sent the workshop to the wrong cars.

Slot Planner on the same file (42 flagged cars): with 12 slots, history expects about 6.4 breakdowns among the 12 booked cars and about 12.6 among the 30 left waiting. With 30 slots it is about 13.6 against 5.4. Dragging the slider shows the user what each extra slot buys.

**Limits, stated plainly:** only 26 breakdowns in 120 cars, and the score was tuned on the same file. This is a promising lead to test on real history, not proof. The planner shows where the risk sits; it does not claim that a service prevents every breakdown.

## What it is worth

An early catch is worth your cost of an unplanned breakdown (towing, a replacement car, lost days) minus the cost of one extra inspection. Using the sample's own rates:

> value per 100 Watch cars inspected ≈ 20 breakdowns found early × (breakdown cost − inspection cost) − 80 inspections that found nothing × inspection cost

Plug in your numbers. If one breakdown costs far more than one inspection, the Watch list pays for itself even at a 20% hit rate. If it doesn't, don't use it. The page makes that call easy to check because it shows its own hit rate.

## How to run it

```
pip install pandas        # only needed once
python radar.py           # then open http://127.0.0.1:8000
```

Everything stays on your computer. Drop your own CSV on the page (columns: `car_id`, `odometer_km`, `km_since_service`, `avg_daily_km`; optional `broke_down` to see the backtest).
