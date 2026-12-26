# WattWise Pakistan: Software Requirements Specification

Version 1.0 (draft for approval), 26 December 2026
Companion documents: [Implementation plan](02-IMPLEMENTATION-PLAN.md), [Training plan](03-TRAINING-PLAN.md), [Testing plan](04-TESTING-PLAN.md)

## 1. Summary

WattWise Pakistan reads a Pakistani electricity bill, checks it against the official tariff and billing rules, compares the usage with what is normal for that home, and produces a report with evidence for every finding.

It keeps the look and the eight-tab structure of the existing [WattWise](https://github.com/hassanahsan843-pixel/WattWise) app. The London data, pound tariff and London-trained models are replaced.

**Can one bill predict every anomaly? No.** One bill is enough for most billing checks and for large changes in usage. It cannot show what happened at a particular hour, and it may not show how many days it covers. The solution is one required upload (the bill) plus three optional upload sections. Section 3 gives the evidence.

### Decisions that need your approval

| # | Decision | Recommendation |
|---|---|---|
| D1 (**approved** 26 Dec 2026) | Inputs | One required bill, plus optional older bills, meter photo and smart-meter file |
| D2 | Front end | Keep Streamlit, because you asked for an exact clone. Move to Next.js only if a utility agrees to a pilot |
| D3 | First scope | IESCO residential (A-1) bills first, then A-2 commercial, then other DISCOs |
| D4 | First pitch | Consider MEPCO as well as IESCO (section 2.2) |
| D5 | Extra tab | Add one "Bill Evidence" tab to the existing eight |

## 2. Background

### 2.1 Purpose

- **Consumers** learn whether a bill looks right, why, and what to do next.
- **Utilities** find faulty bills before they are issued or disputed.

WattWise is advisory. It never changes an official bill and never accuses a consumer or utility of fraud.

### 2.2 Evidence that the problem is real

NEPRA's [inquiry into excessive billing](https://nepra.org.pk/publications/NEPRA%20Excessive%20Billing%20Inquiry%20Report.pdf) for July and August 2023 reported:

| Finding | Figure |
|---|---|
| Consumers billed for more than 30 days, all DISCOs, both months | 10,687,614 |
| MEPCO | 7,990,319 |
| GEPCO | 1,655,422 |
| LESCO | 1,336,048 |
| IESCO | 45,850 |

The DISCO figures add the two monthly totals in table 3.2, so one consumer can be counted twice. The report's overall total is lower than the sum of its DISCO rows, so quote either the total or a DISCO row with its source, not a percentage share.

The inquiry also found missing or unreadable meter snapshots, and snapshots that disagree with the bill.

**What this means for the pitch.** IESCO was among the least affected companies in this table. The case for WattWise is stronger at MEPCO, GEPCO, FESCO or LESCO. IESCO is still a sensible technical starting point because its tariff page is public and readable. The data is from 2023, so ask each utility for current figures.

### 2.3 Why a small error is expensive

A small change in units can move a home into a much dearer slab. These are base-tariff amounts for a 2 kW home, before taxes and adjustments, calculated from [SRO 279(I)/2026](https://www.iesco.com.pk/tariff-guide):

| Case | Energy | Fixed | Total |
|---|---:|---:|---:|
| 200 units, protected | Rs 2,355.00 | Rs 600 | **Rs 2,955.00** |
| 201 units, unprotected | Rs 6,653.10 | Rs 700 | **Rs 7,353.10** |
| 300 units, unprotected | Rs 9,930.00 | Rs 700 | **Rs 10,630.00** |
| 301 units, unprotected | Rs 10,974.46 | Rs 800 | **Rs 11,774.46** |

One extra unit can add about Rs 4,398. This is why a 33-day reading cycle matters. The table assumes an unprotected home pays its slab rate on all units, which is how we read the note that only protected consumers get the previous-slab benefit. It must be confirmed on real bills (OQ-2).

## 3. Is one bill enough?

### 3.1 What a bill must contain

The [Consumer Service Manual](https://iesco.com.pk/storage/CSM.pdf), clause 6.4.1, says a bill shall generally include tariff, load, meter number, reading date, present and previous readings, import and export units, **meter snapshots**, units consumed, **12 months of billing history**, taxes, adjustments, arrears and installments. Clause 6.1.3 makes snapshots mandatory, with a printed time-stamp and location.

The list does not include:

- the **previous reading date**, so billing days may not be available from one bill;
- connection phase;
- protected or unprotected status by name;
- hourly or daily usage.

### 3.2 Measured result

We tested this on real Pakistani homes: 59 households from [REWDP](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html), 465 home-months. We added artificial faults and measured how many were caught when 5% of normal months were wrongly flagged. Homes used for testing were never used for fitting.

| Fault added | Bill without history | Bill with history table |
|---|---:|---:|
| Usage up 25% | 8% | 17% |
| Usage up 50% | 14% | 38% |
| Usage doubled | 26% | **77%** |
| Usage tripled | 51% | **96%** |
| Usage halved | 22% | 67% |
| Usage down 80% | 74% | **99%** |
| Extra 0.3 kW every night | 6% | 13% |
| Extra 1 kW on 10 nights | 6% | 14% |
| Five one-hour 3 kW spikes | 5% | 8% |

What this shows:

1. **The history table is essential.** It must be treated as a critical field.
2. **Big changes are detectable from one bill.** Small ones mostly are not.
3. **Short faults are invisible on a bill.** Rates of 5 to 14% are close to the 5% expected by chance.
4. Hourly data helps but is not a cure. A very simple hourly detector caught 27% of the 10-night faults, 20% of the spikes and only 8% of the all-month night faults. The trained hourly model must beat this.

Limits: faults were artificial, most homes had at most 11 earlier months, the sample leans to urban homes, and the model was a simple regression. Script and output: [docs/evidence](evidence/one_bill_feasibility_results.txt).

### 3.3 Input design

| Section | Required? | What it unlocks |
|---|---|---|
| **1. Current bill** (PDF or photo) | Yes | Billing arithmetic, tariff, slab, readings, snapshot match, protected-status check, large usage changes, next-month estimate |
| **2. Older bills** (up to 12) | Optional | Billing days, carried-forward units, reading continuity between bills, average-billing and repeat patterns |
| **3. Meter photo taken today** | Optional | Checks that the bill's reading is plausible against the physical meter |
| **4. Smart-meter or logger file** (CSV) | Optional | Hourly anomalies, night-time load, Live Monitor and the full Usage Explorer |

If the billing period is not printed, the app asks one question: "On what date was your previous meter reading?" It never shows a long form.

## 4. Users

| User | Main need |
|---|---|
| Consumer | Understand one bill in plain English or Urdu |
| Reviewer | Correct uncertain fields and confirm or reject findings |
| Utility analyst | Check batches of bills and see patterns by area and fault type |
| Administrator | Manage tariffs, users, retention and models |

## 5. Scope

**Version 1:** IESCO A-1 residential; PDF and photo input; the four upload sections; rule checks; usage model; report; reviewer queue; the cloned dashboard.

**Version 2:** A-2 commercial, time-of-use demand checks, net metering and net billing, MEPCO and LESCO layouts, utility batch upload.

**Out of scope:** changing official bills; proving theft or meter damage; automated downloading from bill portals; CNIC or NADRA data; claims about utilities whose bills have not been tested.

## 6. Functional requirements

Priority: **M** must, **S** should, **C** could (later).

### 6.1 Upload

| ID | Requirement | Pri |
|---|---|---|
| FR-01 | Accept one bill as PDF, JPG or PNG, up to 20 MB and 10 pages | M |
| FR-02 | Check the file's real type, not only its extension; reject encrypted or damaged files with a clear message | M |
| FR-03 | Scan files for malware in any hosted deployment | M |
| FR-04 | Store the original unchanged with a SHA-256 hash; detect repeat uploads | M |
| FR-05 | Provide the three optional upload sections and say what each unlocks | M |
| FR-06 | Ask for consent before processing, with a separate, optional consent for training use | M |
| FR-07 | Show processing progress and let the user leave and return | S |

### 6.2 Reading the bill

| ID | Requirement | Pri |
|---|---|---|
| FR-10 | Identify the DISCO, tariff group and whether the file is digital or scanned | M |
| FR-11 | Use embedded text for digital PDFs; use OCR only when needed | M |
| FR-12 | Correct rotation, perspective, shadow and contrast in photos | M |
| FR-13 | Extract the fields in section 8, including the 12-month history table | M |
| FR-14 | Read English and Urdu labels through a maintained dictionary | M |
| FR-15 | Find the meter snapshot, read its digits and any register code, and keep "unknown" when unclear | M |
| FR-16 | Save page, position, method and confidence for every value | M |
| FR-17 | Never invent a missing value; leave it empty with a reason | M |
| FR-18 | If a critical value is uncertain, ask only about that value and show its cropped image | M |

### 6.3 Checking the bill

Each check returns **pass**, **fail** or **cannot check**, with the reason. Missing data is never reported as a pass.

| ID | Check | Needs | Pri |
|---|---|---|---|
| FR-20 | Units = (present - previous) x multiplying factor | Bill | M |
| FR-21 | Snapshot reading matches printed present reading | Bill | M |
| FR-22 | Printed components add up to current charges; arrears and installments handled separately | Bill | M |
| FR-23 | Energy charge matches tariff, slab and effective date | Bill | M |
| FR-24 | Fixed charge matches sanctioned load and slab | Bill | M |
| FR-25 | Protected or lifeline status agrees with the usage history | Bill | M |
| FR-26 | Billing period over 30 days, and whether pro-rata protection was applied | Bill + previous date | M |
| FR-27 | Fuel and quarterly adjustments match the notified rate and month | Bill | M |
| FR-28 | Taxes and duties match a verified rule | Bill | S |
| FR-29 | Previous reading equals the last bill's present reading | Older bill | M |
| FR-30 | Carried-forward units appear on the next bill | Older bill | S |
| FR-31 | Defective-meter average follows clause 4.3.1 | Bill + status | S |
| FR-32 | Peak + off-peak = total; demand charge basis is right | Bill | S |
| FR-33 | Import and export handled under the consumer's own contract type | Bill | C |

FR-26 must reproduce the manual's worked examples (clause 6.1.1.1):

| Reading | 30-day units | Carried forward |
|---|---:|---:|
| 54 units in 33 days | 49 | 5 |
| 109 units in 33 days | 99 | 10 |
| 208 units in 33 days | 189 | 19 |
| 309 units in 33 days | 281 | 28 |

For the 208-unit home on a 2 kW load, base cost is Rs 2,811.89 with protection and Rs 7,584.80 without it.

### 6.4 Usage analysis

| ID | Requirement | Pri |
|---|---|---|
| FR-40 | Estimate an expected range of units from the history table, season and weather | M |
| FR-41 | Flag usage outside the range as "unusual", never as "wrong" | M |
| FR-42 | With fewer than three history months, lower confidence and say so | M |
| FR-43 | Forecast next month's units and bill, with a range and the nearest slab limit | M |
| FR-44 | With a meter file, run hourly anomaly detection and the hourly forecast | M |
| FR-45 | Do not show hourly findings when only a bill was supplied | M |

### 6.5 Report

| ID | Requirement | Pri |
|---|---|---|
| FR-50 | For each finding: type, severity, confidence, observed value, expected value, evidence, possible causes, next step | M |
| FR-51 | Clicking a value highlights its place on the bill image | M |
| FR-52 | Name the tariff notification and model version used | M |
| FR-53 | Show a corrected estimate only if every input it needs is verified | M |
| FR-54 | List checks that could not be done and which upload would enable them | M |
| FR-55 | Download as PDF and CSV | M |
| FR-56 | Offer Urdu text | S |

### 6.6 Review and administration

| ID | Requirement | Pri |
|---|---|---|
| FR-60 | Reviewer can correct a field and confirm or reject a finding; both are logged | M |
| FR-61 | Only confirmed outcomes become training labels | M |
| FR-62 | A new tariff becomes active only after a second person approves it | M |
| FR-63 | A user can delete their documents and data | M |
| FR-64 | Utility batch upload and summary | C |

### 6.7 Finding types

| Code | Meaning | Method |
|---|---|---|
| READING_ARITHMETIC | Readings do not produce the billed units | Rule |
| SNAPSHOT_MISMATCH | Snapshot differs from the printed reading | Rule |
| TOTAL_MISMATCH | Charges do not add up | Rule |
| TARIFF_ERROR | Wrong rate, slab or fixed charge | Rule |
| STATUS_ERROR | Protected or lifeline status conflicts with history | Rule |
| LONG_CYCLE | More than 30 days without pro-rata treatment | Rule |
| ADJUSTMENT_ERROR | Fuel, quarterly or tax line conflicts with a verified rule | Rule |
| CONTINUITY_ERROR | This bill does not follow from the previous bill | Rule |
| POSSIBLE_METER_ISSUE | Zero, frozen, reversed or defective-code pattern | Rule + model |
| UNUSUAL_USAGE | Usage outside the expected range | Model |
| HOURLY_PATTERN | Spike, night load or drop | Model, meter file only |
| INSUFFICIENT_EVIDENCE | Not enough reliable data | Rule |

## 7. The cloned website

The theme (near-black "Storm" design, lightning layer, KPI cards, Plotly styling), sidebar, run button, tab order and downloads stay the same. Pound signs, London text and London charts are removed.

| Existing tab | With a bill only | Added with a meter file |
|---|---|---|
| Overview | Bill amount, findings, amount to verify, units against expected | Hourly summary |
| Live Monitor | Month-by-month replay of the 12-month history | Original hourly replay |
| Anomalies | All bill checks and unusual months | Hourly timeline |
| Forecast & Bill | Next month's units, slab and bill in Rs | Hourly 30-day forecast |
| Actions | What to verify, whom to contact, usage advice | Advice by hour |
| Usage Explorer | Monthly history against weather and slab limits | Heatmap, load curve |
| Model Performance | Honest results from Pakistani data | Hourly model results |
| About | Method, sources, limits | Same |
| **Bill Evidence** (new) | Bill image with highlighted fields and confidence | Same |

Sidebar changes: the four upload sections replace the London household list; the £ rate boxes are replaced by the detected tariff, shown read-only; sample bills are provided for demonstrations and marked "synthetic".

## 8. Data requirements

### 8.1 Bill record

| Group | Fields |
|---|---|
| Document | ID, hash, type, upload time, consent |
| Utility | DISCO, tariff code, tariff version, billing month |
| Connection | Pseudonymous consumer key, sanctioned load, phase, connection date, multiplying factor |
| Period | Previous date, reading date, issue date, due date, days, reading type |
| Registers (list) | Measure, previous, present, difference, billed units, unit |
| Snapshot | Image, digits, register code, time-stamp, confidence |
| History (list of 12) | Month, units, billed amount, paid amount |
| Charges | Energy, fixed, fuel, quarterly, financing surcharge, duty, GST, withholding, TV fee, other |
| Balance | Arrears, installments, deferred amount, late surcharge, payable before and after due date |
| Quality | Confidence and status by field; overall score |

Rules: money uses decimal numbers, never floating point; "missing" differs from zero; every value carries its source; records are versioned and never overwritten.

**Critical fields:** units, present and previous reading, reading date, tariff, sanctioned load, energy charge, fixed charge, total, history units.

### 8.2 Tariff data (verified 26 December 2026)

Residential A-1, SRO 279(I)/2026, read from [IESCO's tariff page](https://www.iesco.com.pk/tariff-guide):

| Group | Units | Fixed Rs/kW/month | Rs/kWh |
|---|---|---:|---:|
| Lifeline | up to 50 | none | 3.95 |
| Lifeline | up to 100 | none | 7.74 |
| Protected | 1-100 | 200 | 10.54 |
| Protected | 101-200 | 300 | 13.01 |
| Unprotected | 1-100 | 275 | 22.44 |
| Unprotected | 101-200 | 300 | 28.91 |
| Unprotected | 201-300 | 350 | 33.10 |
| Unprotected | 301-400 | 400 | 36.46 |
| Unprotected | 401-500 | 500 | 38.95 |
| Unprotected | 501-600 | 675 | 40.22 |
| Unprotected | 601-700 | 675 | 41.85 |
| Unprotected | above 700 | 675 | 47.20 |
| Time of use | peak / off-peak | 675 | 46.85 / 34.53 |

Fixed charges use sanctioned load for non-time-of-use homes, and the higher of 50% of sanctioned load or MDI for time-of-use homes.

**Corrections to the original brief**

| Brief said | Finding |
|---|---|
| Protected A-1 has zero fixed charge | Now Rs 200 or Rs 300 per kW |
| Show a corrected bill within ±5% | Dropped; it has no basis. Exact estimate or none |
| Rules give 100% precision | Only if the extraction and tariff are correct. Must be measured |
| Train on 2022-24, test on 2026 | Not possible with public data; REWDP covers about one year |
| Phase follows from load | Not reliable; stays "unknown" unless printed |

### 8.3 Adjustments confirmed from official text

| Item | Rule | Source |
|---|---|---|
| Quarterly adjustment | Rs 1.1948/kWh on bills for December 2026, January and February 2027. Not charged to lifeline or prepaid consumers, or on incremental-package units | [SRO 2356(I)/2026](https://nepra.org.pk/tariff/Tariff/Notifications/2026/12%20Dec/SRO%202356(I)-2026%20Dated%2009-12-2026.pdf) |
| Fixed fuel adjustment (FFCA) | Rs 2.86/kWh on units billed in the same three months, shown as its own line. The usual monthly fuel adjustment is not charged during this period. Lifeline consumers are exempt; the full exemption list must be checked before approval | [NEPRA decision, 8 December 2026](https://nepra.org.pk/tariff/Tariff/Ex-WAPDA%20DISCOS/2026/TRF-100%20XWDISCOS%20FFCA%20OCT-DEC%202026%2008-12-2026%2023084-101.PDF); gazette notice not yet seen |
| Solar contracts signed under the 2015 rules | Net billing applies. Exports earn the national average **power** purchase price until the contract ends, then the average **energy** purchase price. The August 2026 amendment did not change this | [SRO 251(I)/2026](https://nepra.org.pk/Legislation/3-Reg/3.35%20NEPRA%20%20Prosumer%20Regulations%202026/NEPRA%20Prosumer%20Regulations%20(SRO%20251(I)2026)%2009-02-26.PDF), regulation 21 |

### 8.4 Items not yet verified

The app shows these lines but reports "cannot check" until each is confirmed from an official notice.

| Item | Status |
|---|---|
| Electricity duty | Sources conflict on whether bills still carry it |
| GST, withholding threshold, TV fee, financing surcharge | Rates or thresholds unconfirmed |
| Protected-status definition | Reported as 200 units or fewer in each of the past six months; changes were under discussion |
| Whether SRO 279(I)/2026 was later changed | No later one found; a review petition was reported |

## 9. Quality requirements

Targets are proposals until measured on real bills.

| ID | Requirement |
|---|---|
| NFR-01 | Digital PDF result within 15 seconds; photo within 60 seconds, for 95% of files on the reference machine |
| NFR-02 | At least 98% exact match on critical fields for digital PDFs |
| NFR-03 | At least 99% exact match on photo fields accepted without review; the rest go to the user or reviewer |
| NFR-04 | The same bill and versions always give the same rule results |
| NFR-05 | Encrypted transport and storage in hosted deployments; secrets never in Git |
| NFR-06 | Role-based access, separation between utilities, audit log of every view and change |
| NFR-07 | No names, addresses, reference numbers or CNICs in logs, training data or URLs |
| NFR-08 | OCR runs locally; bills are not sent to outside services |
| NFR-09 | Retention period set in configuration and agreed with each partner |
| NFR-10 | Usable on a phone; readable contrast; colour never the only signal |
| NFR-11 | Any past report can be reproduced from its stored versions |
| NFR-12 | Daily backups in hosted deployments, with a tested restore |

**Privacy law.** Sources up to September 2026 say Pakistan had no comprehensive data protection act in force. The design therefore relies on consent, minimal data and deletion. A lawyer should confirm this before a pilot.

## 10. Constraints and dependencies

- **Real bills are the main missing input.** No public set of labelled Pakistani bills was found. Development needs consented samples; see OQ-1.
- **No bill-portal scraping.** Automated access needs written permission.
- **REWDP licence.** LUMS calls the data open source, but no named licence was found. Ask for written permission before commercial use.
- **PRECON access** is through a Google Form that you must complete.
- **scikit-learn must stay at 1.9.1 on this computer.** Windows blocks a file in 1.10.0; 1.9.1 works.

## 11. Open questions

| ID | Question | Who |
|---|---|---|
| OQ-1 | Can you supply 20 to 30 consented real bills, ideally including older months? | You |
| OQ-2 | Do unprotected homes pay one rate on all units, as we read it? | Real bills, then DISCO |
| OQ-3 | Is the previous reading date printed on current IESCO bills? | Real bills |
| OQ-4 | Is protected status printed, or must it be inferred? | Real bills |
| OQ-5 | Will LUMS allow commercial use of REWDP? | You, by email |
| OQ-6 | Which utility is pitched first? | You |

## 12. Acceptance of version 1

1. All **M** requirements have passing tests.
2. Every tariff test case matches to the paisa, and the four manual examples pass.
3. The accuracy gates in the testing plan are met on bills not used in development.
4. No London data, pound sign or London-trained model remains.
5. A person unfamiliar with the project can upload a bill and explain the result.
6. Every performance claim in the app and pitch links to a saved result.
