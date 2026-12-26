# WattWise Pakistan: Testing Plan

Version 1.0 (draft for approval), 26 December 2026
See also: [SRS](01-SRS.md), [Implementation plan](02-IMPLEMENTATION-PLAN.md), [Training plan](03-TRAINING-PLAN.md)

## 1. Aim

Show, with saved evidence, that WattWise reads bills correctly, calculates correctly, flags usage honestly and says so when it does not know.

**The worst failure** is telling a consumer that a correct bill is wrong. The second worst is reporting "pass" when a check could not be done. Both get the strictest tests.

## 2. Test levels

| Level | Covers | When it runs |
|---|---|---|
| Unit | Single functions | Every change |
| Tariff cases | Hand-calculated bills | Every change; blocks release |
| Contract | Bill record, API and report formats | Every change |
| Document | Bills with known correct values | Fast set every change; full set before release |
| Model | Accuracy, leakage, stability | Every model change |
| Integration | Services, database, queue | Every change |
| End to end | Upload to report in a browser | Before merge and release |
| Security | Upload, access, secrets, dependencies | Before merge and release |
| Performance | Speed and load | Before release |
| User | Real people understand the result | Before pilot |

Independent groups run in parallel, so checking stays quick without skipping anything.

## 3. Test data

| Set | Contents | Rule |
|---|---|---|
| A. Synthetic normal | 200 bills | Zero rule failures expected |
| B. Synthetic faulty | At least 30 per fault type, plus pairs | Known fault and location |
| C. Damaged images | Set A with blur, tilt, shadow, compression and cropping | Five severity levels |
| D. Real, development | About half of consented bills | May be used to improve the system |
| E. Real, locked | The other half, split by consumer | Opened only for release tests |
| F. REWDP locked homes | 9 homes | Opened once per model release |

- Two people enter the correct values for real bills separately; differences are settled by a third look.
- Real bills never enter Git. They stay in protected storage.
- With only 20 to 30 real bills, results have wide uncertainty. For example, 30 correct out of 30 still allows a true error rate near 10%. The pilot needs more.

## 4. Tariff cases (SRO 279(I)/2026, before taxes)

Expected values were calculated separately from the code. They must match to the paisa.

| ID | Case | Energy | Fixed | Expected total |
|---|---|---:|---:|---:|
| T01 | Lifeline, 50 units | 197.50 | 0 | 197.50 |
| T02 | Lifeline, 100 units | 774.00 | 0 | 774.00 |
| T03 | Protected, 100 units, 2 kW | 1,054.00 | 400 | 1,454.00 |
| T04 | Protected, 150 units, 2 kW | 1,704.50 | 600 | 2,304.50 |
| T05 | Protected, 200 units, 2 kW | 2,355.00 | 600 | 2,955.00 |
| T06 | Unprotected, 201 units, 2 kW | 6,653.10 | 700 | 7,353.10 |
| T07 | Unprotected, 250 units, 3 kW | 8,275.00 | 1,050 | 9,325.00 |
| T08 | Unprotected, 300 units, 2 kW | 9,930.00 | 700 | 10,630.00 |
| T09 | Unprotected, 301 units, 2 kW | 10,974.46 | 800 | 11,774.46 |
| T10 | Unprotected, 400 units, 2 kW | 14,584.00 | 800 | 15,384.00 |
| T11 | Unprotected, 401 units, 2 kW | 15,618.95 | 1,000 | 16,618.95 |
| T12 | Unprotected, 700 units, 2 kW | 29,295.00 | 1,350 | 30,645.00 |
| T13 | Unprotected, 701 units, 2 kW | 33,087.20 | 1,350 | 34,437.20 |
| T14 | Time of use, 60 peak + 300 off-peak, 5 kW load, MDI 3.2 kW | 13,170.00 | 2,160 | 15,330.00 |
| T15 | Commercial A-2, 100 units, below 5 kW | 3,744.00 | 1,000 | 4,744.00 |

T06 to T13 assume one rate on all units (open question OQ-2). **At least three real bills must confirm this before the tariff is marked approved.**

**Long-cycle cases from the Consumer Service Manual:**

| ID | Reading | Bill now | Carry forward | Status kept |
|---|---|---:|---:|---|
| P01 | 54 units, 33 days | 49 | 5 | Lifeline |
| P02 | 109 units, 33 days | 99 | 10 | Lifeline |
| P03 | 208 units, 33 days | 189 | 19 | Protected |
| P04 | 309 units, 33 days | 281 | 28 | 201-300 slab |

The first three round down and P04 (280.9) rounds up, so the manual's rounding is not consistent with always rounding down. Rounding to the nearest unit fits all four.

**Other tariff tests**

- Every slab edge: last unit, first unit, zero units.
- Effective dates: the day before, the day of and the day after a change.
- An unapproved tariff or tax returns "cannot check".
- A missing load or status returns "cannot check", not a guess.
- More units never lower the bill within one status (checked on random inputs).

## 5. Reading tests

| ID | Situation | Expected |
|---|---|---|
| D01 | Clean digital PDF | All critical fields exact |
| D02 | Scan or phone photo | Exact, or sent for confirmation |
| D03 | Tilt, shadow, blur | Confidence drops as damage rises |
| D04 | Urdu and English labels | Correct field |
| D05 | Same number in several places | Correct meaning for each |
| D06 | Snapshot missing or unreadable | "Cannot check"; the rest continues |
| D07 | Snapshot shows another register | No false mismatch |
| D08 | History table partly cut off | Rows read; missing rows marked |
| D09 | Second page missing | Clear message |
| D10 | Not an electricity bill | Rejected politely |
| D11 | Different DISCO | Recognised; unsupported checks stated |
| D12 | Credits and negative adjustments | Sign preserved |
| D13 | Meter changed in the period | No false "reversed reading" |

Measure exact match by field, wrong-but-confident rate, review rate and confidence calibration. **Wrong-but-confident critical values must stay at or below 1%.**

## 6. Finding tests

For each finding code in SRS section 6.7:

1. a faulty bill triggers it;
2. a normal bill does not;
3. a bill with missing inputs returns "cannot check";
4. the evidence points to the right place on the bill;
5. two faults together are both reported.

| Measure | Gate |
|---|---|
| Synthetic normal bills with a rule failure | 0 of 200 |
| Rule faults found when fields are correct | 100% |
| Rule faults found from the image, whole pipeline | At least 95% |
| Correct real bills with a high-severity finding | 0 in the locked set |

The first two gates test the logic only. The last two show real usefulness.

## 7. Model tests

| ID | Test | Pass condition |
|---|---|---|
| M01 | No home in both training and test | Automatic check |
| M02 | No copied homes (all 10 Peshawar pairs removed) | 59 unique homes |
| M03 | Future months never used as input | Changing later data does not change the result |
| M04 | Shuffled targets | Performance falls to chance |
| M05 | Better than baselines | Training plan gates |
| M06 | Range coverage | 75 to 85% for an 80% range |
| M07 | Results by city, usage level and history length | Reported; weak groups named |
| M08 | Same seed and data | Same result |
| M09 | Extreme or missing input | Safe message, no crash |
| M10 | Hot month with normal high usage | Not flagged only because it is summer |
| M11 | Saved model equals tested model | Hash matches |

Model tests are written before final training, and the gates are not loosened afterwards.

## 8. Website tests

**Clone check.** Screenshots of each tab are compared with the original at phone, tablet and desktop size. Theme, sidebar, tab order and card style must match; only agreed content changes.

| ID | Journey | Expected |
|---|---|---|
| E01 | Upload one clean bill | Full report, no typing needed |
| E02 | Bill with one unclear field | One question only |
| E03 | Add an older bill | Continuity and billing-day checks become available |
| E04 | Add a meter file | Hourly tabs become active |
| E05 | Bill only | Hourly features explain why they are unavailable |
| E06 | Click a finding | Correct bill area highlighted |
| E07 | Download PDF and CSV | Same values as the screen |
| E08 | Delete my data | File, record and derived images are gone |
| E09 | Close and return during processing | Result is still available |
| E10 | Search the app for "£", "London", "MAC0" | No results |

Also check keyboard use, contrast, Urdu right-to-left layout, and slow connections.

## 9. Security and privacy tests

- Renamed executables, encrypted PDFs, oversized files, image bombs and damaged files are rejected safely.
- The harmless EICAR test file is caught by the scanner.
- One user cannot open another user's bill by changing its ID; the same applies between utilities.
- Text inside a bill cannot run as code in the page, PDF or CSV.
- Logs, errors, analytics and model files contain no personal details.
- Secrets, dependencies and container images are scanned.
- Backup restore is tested before the pilot.
- An independent security test is done before real utility data is accepted.

## 10. Performance tests

| Test | Target |
|---|---|
| Digital PDF, 95th percentile | 15 seconds |
| Photo, 95th percentile | 60 seconds |
| 20 uploads together | All finish; none lost |
| Worker stops midway | Job resumes once, with no duplicate |
| Database, storage or weather service down | Clear message; rule checks continue where possible |

Load tests run only on our own test environment.

## 11. User test

At least eight people, including some who are not technical and some who prefer Urdu, each upload a sample bill.

- At least 7 of 8 can say what was found and what to do next.
- Nobody believes that WattWise changed the bill or proved wrongdoing.
- Every confusing phrase is recorded and rewritten.

## 12. Pilot test

1. The utility supplies a random sample of bills, not only disputed ones.
2. WattWise runs silently; nobody acts on its output.
3. Utility experts judge a sample of **flagged and unflagged** bills without seeing WattWise's answer.
4. Report confirmed findings, false alarms and missed errors, with uncertainty.
5. Consumers see results only after both sides approve.

Proposed target: at least 90% of high-severity findings confirmed. Whether this is reached is unknown until the pilot. Overall recall needs the unflagged sample; without it no recall figure may be claimed.

## 13. Release gate

A release is blocked if any of these is true:

- a tariff or long-cycle case fails;
- the bill or report format changes without a version update;
- a critical security problem is open;
- a model gate is missed and the claim has not been narrowed;
- the locked set shows a correct bill marked as a high-severity error;
- a required test was skipped without a written reason.

Each release stores the test report, data hashes, versions, known problems and approver.

## 14. Severity of defects

| Level | Example | Action |
|---|---|---|
| Critical | Wrong charge, false accusation, data leak | Stop release |
| High | Critical field wrong with high confidence | Fix before release |
| Medium | Chart or wording misleading | Fix before pilot |
| Low | Cosmetic | Schedule |

## 15. Requirement coverage

| Requirements | Tests |
|---|---|
| FR-01 to FR-07 | Sections 8 and 9; D10 |
| FR-10 to FR-18 | Section 5; E02 |
| FR-20 to FR-33 | Sections 4 and 6; E03 |
| FR-40 to FR-45 | Section 7; E04, E05 |
| FR-50 to FR-56 | Sections 6 and 8 |
| FR-60 to FR-64 | Sections 8, 9 and 12 |
| NFR-01 to NFR-12 | Sections 5, 9, 10 and 13; M08, M11 |

The project keeps a table linking each requirement ID to its test name. The automatic build fails if a **must** requirement has no test.
