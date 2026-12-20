# Bakery Forecast

How many items should a bakery make tomorrow if each missed sale costs three units and each leftover costs one?

[Read the project write-up and view the cover image](project-writeup.md).

## Quick start

Use Python 3.10 or later. From the top level of the GitHub checkout, run these commands. The demo generates its sample demand data, so Python’s standard library is all you need.

```sh
cd 2026-12-20-bakery-forecast
python forecast.py
python -m unittest -v
```

## Experiment

The generator starts on Monday and simulates 140 days with seed 42. Demand is 40 on weekdays and 64 on weekends plus uniform integer noise from −9 to 9. After eight weeks of history, each policy sees only prior days and makes 84 daily decisions.

The weekly mean rounds the previous seven days' average. Last week copies demand seven days ago. The third policy sorts the last eight observations for tomorrow's weekday and takes the sixth smallest. This is the empirical 75th percentile because the shortage cost accounts for 3 / (3 + 1) of the combined unit costs. It minimizes historical cost on that sample, choosing the lower quantity on ties.

## Example output

```text
policy       excess  missed  cost
weekly mean     433     448  1777
last week       266     285  1121
weekday q75     306     127   687
```

Compared with copying last week, baking 40 extra unsold items across the evaluation period accompanies 158 fewer missed sales. The net saving is 158 × 3 − 40 = 434 cost units.

## Limitations

The simulation reveals full demand even on stockout days. Real sales can hide unmet demand. The stable weekend pattern favors weekday matching, and eight samples per weekday give a coarse quantile. Costs are illustrative and exclude capacity constraints, holidays and carryover.
