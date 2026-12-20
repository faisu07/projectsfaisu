# Bakery Demand Forecasting

![Bakery Demand Forecasting. A weekday quantile policy had 38.7% lower simulated cost than the previous-week baseline.](bakery-cover.jpg)

**How many croissants should a bakery make tomorrow if a missed sale costs three times as much as a leftover?**

In the latest project from my AI-assisted ML lab, I tested three ways to make that decision. The most effective in this simulation used the 75th percentile of past demand for the same day of the week.

Over 84 simulated days, total cost fell from **1,121 to 687 units** compared with copying the previous week’s demand. That’s **38.7% lower simulated cost**, with 158 fewer missed sales and 40 more leftovers.

The next challenge is working with real sales data. Once a bakery sells out, the sales record can’t tell you how many customers would have bought more.

[Python code, tests, and experiment](README.md)

#AI #MachineLearning #DataScience #AIProjects #AIJobs
