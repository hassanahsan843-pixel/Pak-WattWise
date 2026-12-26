# WattWise Pakistan: Data and Model Training Plan

Version 1.0 (draft for approval), 26 December 2026
See also: [SRS](01-SRS.md), [Implementation plan](02-IMPLEMENTATION-PLAN.md), [Testing plan](04-TESTING-PLAN.md)

## 1. Summary

- **Rules, not machine learning, check the bill's arithmetic and tariff.** A model should not guess what a published rate already states.
- **Models judge whether usage is unusual.** They train on Pakistani household data.
- **No public data can train a "billing error" classifier.** That needs confirmed cases from a utility, so it is a later, gated step.
- **More parameters will not automatically mean more accuracy.** Only 59 homes are available. We test many features but keep only those that improve results on homes the model has never seen.

## 2. Data sources

### 2.1 Checked and usable

| Source | What we found | Use |
|---|---|---|
| [REWDP](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html) (LUMS) | Downloaded and read. 59 homes in Lahore, Multan, Peshawar, Karachi, Islamabad and Skardu; one-minute readings; about one year, mostly Nov 2023 to Oct 2024 | Main training data |
| REWDP weather | Hourly temperature, humidity, rain and solar for six cities; the Islamabad file runs Jul 2023 to Nov 2024 | Training features |
| REWDP metadata | 46 columns: people, area, air conditioners, connection type and more | Analysis; optional features |
| [NASA POWER](https://power.larc.nasa.gov/docs/services/api/) | API tested for Islamabad; no key needed | Weather for new bills |
| [IESCO tariff](https://www.iesco.com.pk/tariff-guide), [NEPRA](https://www.nepra.org.pk/) | Read | Rules and synthetic bills |

### 2.2 Needs action first

| Source | What is needed | Possible use |
|---|---|---|
| [PRECON](https://web.lums.edu.pk/~eig/precon.html) (42 homes, one year) | You complete the LUMS form | Independent test set |
| [RDDCP](https://data.mendeley.com/datasets/97n5yhj28r/1) (4,760 consumers, CC BY 4.0) | Download and inspect the columns | Realistic mix of usage and tariffs |
| Consented bills | You collect them | OCR and rule testing |
| Utility records | Signed agreement | Confirmed labels |

### 2.3 Not used for training

- **London data:** different climate, appliances and tariff. It is removed.
- **SGCC (China) theft data:** labelled, but the labels mean theft by Chinese customers, not faulty Pakistani bills. It may be used for research comparison, never for a claim about Pakistan.
- **Complaint reports:** totals only. A complaint is not a confirmed error.
- **CNIC or NADRA data:** never.

### 2.4 Problems already found in REWDP

| Problem | Effect | Treatment |
|---|---|---|
| The archive holds the 10 Peshawar homes twice (69 files, 59 homes); House 21's copies are byte-identical | The same home could be in training and test, inflating scores | Remove by house number and confirm with a content hash |
| Under 80% of hours present in four homes (7, 45, 53, 58) | Wrong monthly totals | Keep only months with at least 90% of hours |
| Repeated timestamps, over 100,000 in Houses 53 and 58 | Double counting | Remove duplicates before totals |
| Homes 25, 47 and 55 cover less than a year | Short history | Use, but record history length |
| Different start and end dates | Uneven seasons | Match weather by actual date |
| Some homes have net meters; solar may hide usage | Grid use looks low | Label and test separately |

Figures per home: [rewdp_quality.csv](evidence/rewdp_quality.csv). It lists all 69 files, so the Peshawar homes appear twice.

**Main weakness:** 59 mostly urban homes for one year cannot represent all of Pakistan, and there is no second summer to learn from.

## 3. Models

| ID | Model | Input | Output | Stage |
|---|---|---|---|---|
| M0 | Tariff and rules engine (not ML) | Bill record | Pass, fail, cannot check | First |
| M1 | Expected units | History table, weather | Low, middle and high estimate | First |
| M2 | Unusual-usage score | M1 error | Calibrated score | First |
| M3 | Unusual history shape (Isolation Forest) | 12-month pattern | Supporting signal | Only if it adds value |
| M4 | Hourly anomaly and forecast | Meter file | Flagged hours, 30-day forecast | Second |
| M5 | Confirmed-error classifier | All evidence | Probability by type | After enough labels |
| M6 | Text and digit reading | Images | Values with confidence | Pretrained, tuned later |

### 3.1 M1: expected units

**Target:** log(this month's units / the home's average). This stops large homes from dominating.

**Compare, in this order:**

1. Last month's units (baseline)
2. Weather-weighted average of similar months (baseline)
3. Regularised regression
4. Gradient boosting with quantile loss (LightGBM or scikit-learn)

Choose the simplest model within one standard error of the best.

**Result to beat** (quick regression, homes held out):

| Method | Typical error (median) |
|---|---:|
| No history | 42% |
| Last month | 23% |
| History + weather regression | **18%** |

### 3.2 Candidate features

About 40 candidates, all available from a real bill or public data:

| Group | Candidates |
|---|---|
| Recent use | Last month, 2 months ago, 3- and 6-month averages, trend |
| Same season | Same month last year, weather-weighted average, difference from last year |
| Shape | Highest, lowest, spread, number of near-zero months, repeated values |
| Weather | Cooling and heating degree-days now, last month and change; humidity; solar |
| Calendar | Month, Ramadan days, Eid, public holidays, billing days |
| Connection | Sanctioned load, units per kW, tariff, time-of-use flag |
| Slab | Distance to 100, 200 and 300 units; months above 200 |
| Data quality | Months of history, OCR confidence |
| Hourly (M4 only) | Night, evening and peak shares; base load; hour-of-week deviation; rolling measures |

Rules:

- A feature must exist when a real user uploads a bill. Appliance data from REWDP is not on a bill, so it is not an M1 input.
- "Same month last year" is on real bills but not in REWDP, so it cannot be trained yet. Until longer data arrives it is used only as a displayed comparison.
- Remove one group at a time and measure. Drop any group that does not help on unseen homes.
- City names are not used as an input; weather is, so new cities can work.

### 3.3 M2: unusual usage

Convert M1's error into a score by comparing it with errors on normal held-out months. Set separate limits for high and low usage and for short and long histories.

**Why wording and limits matter.** Suppose 2% of bills have doubled usage, we catch 77%, and we wrongly flag 5% of the rest. Then only about **24% of flags are real**. Therefore:

- the app says "unusual, please verify", not "error";
- we also report results at a 1% false-alarm rate;
- a usage flag gets high severity only when a rule finding supports it.

### 3.4 M4: hourly models

Reuse the existing `features.py`, `anomaly.py` and `forecast.py` designs, retrained on REWDP hourly data. Compare with the rolling Z-score and with last week's pattern. The old London scores (F1 0.78, MAE 0.40 kWh) must not be quoted for the Pakistani product.

### 3.5 M5: confirmed errors

Not trained until all of these exist:

- written permission to use the data;
- at least 200 confirmed cases for each error type, and at least 2,000 confirmed normal bills (starting proposals, to be revised with a learning curve);
- labels made from an independent check, with two reviewers agreeing on a sample;
- cases from more than one area and season.

Until then the app does not show a "probability of billing error".

### 3.6 M6: document reading

1. Use embedded PDF text where present.
2. Compare PaddleOCR and Tesseract on the same real bills, including Urdu.
3. Use separate digit reading for meter snapshots.
4. Fine-tune only if measured accuracy misses the target. Split by bill **and** consumer.
5. Calibrate confidence, so that "99% sure" is right about 99% of the time.

Check the licence of every OCR model before commercial use.

## 4. Synthetic data

Synthetic bills test the rules and the reader. They are always marked synthetic and never counted as real-world accuracy.

**Normal bills:** REWDP monthly units + verified tariff + random load, dates and layout.

**Faults, each added alone and in pairs:**

| Fault | How it is made |
|---|---|
| Long cycle | 31 to 45 days, no pro-rata treatment |
| Lost protected status | Unprotected rate despite a qualifying history |
| Wrong slab or date | Neighbouring slab, or an old tariff |
| Wrong fixed charge | Wrong load or rate |
| Reading error | Swapped digits; present below previous; wrong factor |
| Snapshot mismatch | Image digits differ from the printed value |
| Addition error | One component changed, total unchanged |
| Usage change | +25%, +50%, x2, x3, -50%, -80% |
| Meter behaviour | Zero, frozen, rollover, replacement |
| Hourly | Spikes, night load, sudden drop |
| Image damage | Blur, tilt, shadow, compression, missing corner |

The generator must be written separately from the rules engine. If they share code, they share mistakes. Real bills remain the final check.

## 5. Splitting the data

| Split | Method | Purpose |
|---|---|---|
| Main | 10 groups by home | Performance on new consumers |
| City | Leave one city out, six times | Performance in a new region |
| Time | Fit on earlier months, test on later months | Seasonal change |
| Final | 9 homes locked away, chosen across cities before tuning | One final check |
| External | PRECON, if granted | Independent confirmation |

Rules: one home is never on both sides; scaling, limits and feature choice use training homes only; the final homes are opened once; synthetic copies stay with their source home.

## 6. Measures and gates

| Model | Report | Gate |
|---|---|---|
| M1 | Median error, WAPE, range coverage | Error at or below 18%, and better than last month by at least 3 points; 80% range covers 75 to 85% |
| M2 at 5% false alarms | Catch rate by fault | Doubled usage at least 77%; halved at least 67% |
| M2 at 1% false alarms | Same | Report; no gate yet |
| M4 anomalies | Precision, recall, F1 by type | Beats Z-score on every fault type |
| M4 forecast | MAE, WAPE | Beats last week and 4-week median |
| M6 | Exact match by field | SRS NFR-02 and NFR-03 |

Always include: 95% ranges calculated by home, results by city and usage level, and the baseline beside the model. Accuracy alone is never reported, because most bills are normal.

If a gate is missed, we publish the real number and narrow the claim. We do not change the test.

## 7. Training steps

1. **Get data.** Download with a script; save source, date and hash. Keep raw files read-only.
2. **Clean.** Apply section 2.4. Save a quality report.
3. **Build tables.** Hourly and monthly tables, joined with weather by date.
4. **Lock the split.** Save home lists before looking at results.
5. **Run baselines.**
6. **Reproduce** the feasibility result with [one_bill_feasibility.py](evidence/one_bill_feasibility.py).
7. **Train M1**, compare models, test feature groups.
8. **Set M2 limits** using training homes only.
9. **Train M4.**
10. **Draw a learning curve** with 10, 20, 35 and 50 homes to see whether more homes would help.
11. **Test once** on the locked homes.
12. **Write a model card:** data, results, weak groups, allowed and forbidden uses.
13. **Register** the model with its data hash, code version and settings.

**Hardware:** a normal laptop CPU is enough for M1 to M4. The full cleaning run on this computer took about 25 seconds and the feasibility test about 6 seconds. OCR fine-tuning would need a GPU.

## 8. Explanations

- Rules show the formula, the numbers and the clause or SRO.
- M1 shows the three largest reasons, such as "hotter month" or "above every month in your history".
- Explanations describe the model's reasoning, not proven causes. A possible cause is always labelled "possible".

## 9. After launch

| Watch | Action |
|---|---|
| New tariff notice | Update rules; no retraining, since M1 predicts units |
| Rising M1 error for a month or city | Investigate, then retrain |
| Falling OCR confidence | Check for a new bill layout |
| Reviewer rejects many findings | Raise the limit or fix the rule |
| New confirmed labels | Add to the next dataset version |

A new model replaces the old one only if it passes every gate and is no worse in any city by more than the agreed margin. The old model stays ready for rollback.

## 10. Claims we may and may not make

| Allowed (with the source) | Not allowed |
|---|---|
| "Tested on 59 real homes in six Pakistani cities" | "Trained on IESCO bills" |
| "Caught 77% of artificially doubled months at a 5% false-alarm rate" | "77% accurate" |
| "Checks bills against SRO 279(I)/2026" | "Detects all anomalies" |
| "Finds unusual usage for review" | "Detects theft" or "proves meter faults" |
