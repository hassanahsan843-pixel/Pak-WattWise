# WattWise Pakistan: Implementation Plan

Version 1.0 (draft for approval), 26 December 2026
See also: [SRS](01-SRS.md), [Training plan](03-TRAINING-PLAN.md), [Testing plan](04-TESTING-PLAN.md)

## 1. Approach

Build one complete path first: **one digital IESCO bill in, one correct report out**. Then add photos, models, optional uploads and utility features.

Principles:

1. Rules before machine learning.
2. Every value can be traced to a place on the bill.
3. "Cannot check" is a valid answer; a guess is not.
4. One Python package used by both the website and the API.
5. Add infrastructure only when a stage needs it.
6. A phase ends when its exit test passes, not on a date.

The original brief proposed 16 weeks. This plan uses exit tests instead, because the main delays (real bills, permissions, utility agreements) are outside our control.

## 2. Architecture

```text
Bill PDF/photo   Older bills   Meter photo   Meter CSV
       \             |             |            /
        v            v             v           v
   Upload checks: type, size, malware, hash, consent
        |                                      |
   Read document: PDF text -> OCR -> fields    Clean hourly data
        |                                      |
   Bill record (one format, with sources)      |
        |                                      |
   Quality check --> ask user about ONE field / reviewer
        |                                      |
   +----+-------------+                        |
   v                  v                        v
 Rules engine     Usage model (M1, M2)     Hourly models (M4)
   ^                  ^
 Tariff files      Weather (NASA POWER)
   +---------+--------+------------------------+
             v
   Findings: evidence, confidence, next step
             v
   Streamlit dashboard, PDF report, API
```

### 2.1 Two deployment stages

| | Stage A: product demo | Stage B: utility pilot |
|---|---|---|
| Website | Streamlit | Streamlit, or Next.js if agreed |
| Processing | Same machine, background process | FastAPI + Celery + Redis |
| Database | SQLite | PostgreSQL |
| Files | Local private folder | MinIO or S3, encrypted |
| Sign-in | None; local use only | Roles and separate utilities |
| Hosting | One machine or Docker Compose | Utility or private cloud |

Database and file access sit behind small interfaces, so moving from A to B does not change the checking code. **Stage A must not be put on the public internet with real bills.** Kubernetes, Kafka and Terraform are left out until measured load or a partner requires them.

### 2.2 Technology

| Need | Choice | Note |
|---|---|---|
| Language | Python 3.12 | The existing app supports it; this computer also has it |
| Website | Streamlit, Plotly | Same as the existing app |
| Bill record | Pydantic v2 | Decimal money |
| PDF | pdfplumber or pypdfium2 | PyMuPDF is AGPL or commercial; get a licence before using it in a closed product |
| Images | OpenCV, Pillow | |
| OCR | PaddleOCR and Tesseract compared | Choose from results on real bills |
| Models | scikit-learn, LightGBM if it wins | |
| API | FastAPI | Stage B |
| Tracking | Saved run files; MLflow in stage B | |
| Tests | pytest, Playwright | |
| Automation | GitHub Actions | |

## 3. What happens to the existing code

The new project starts as a copy of WattWise, with its history kept.

| File | Action |
|---|---|
| `app/theme.py` | **Keep**; add finding colours and Urdu support |
| `app/app.py` | **Keep the layout**; split into one file per tab; replace data, currency and wording |
| `src/bill.py` | **Replace** with the tariff engine |
| `src/preprocess.py` | **Adapt** for REWDP and meter files |
| `src/features.py`, `anomaly.py`, `forecast.py` | **Adapt and retrain** for meter files |
| `src/explain.py`, `recommend.py` | **Rewrite** for Pakistani findings, appliances and clauses |
| `src/evaluate.py`, `learning_curve.py`, `tune_*.py` | **Adapt** to splits by home |
| `data/raw/london*`, UK holidays, UK weather | **Remove** |
| `models/*.joblib` | **Remove**; London-trained |
| `reports/`, `notebooks/`, `package_submission.py` | **Remove** from the product; they stay in the old repository |
| `tests/` | **Keep the pattern**; replace the cases |

## 4. Folder structure

```text
wattwise-pakistan/
├── app/                      # Streamlit site
│   ├── app.py                # Page setup, sidebar, tab order
│   ├── theme.py
│   ├── uploads.py            # Four upload sections
│   └── tabs/                 # overview, live_monitor, anomalies, forecast_bill,
│                             # actions, usage_explorer, model_performance, about,
│                             # bill_evidence
├── wattwise/
│   ├── schema/               # bill.py, finding.py, report.py
│   ├── ingest/               # validate.py, store.py, consent.py
│   ├── reading/              # classify.py, pdf_text.py, image.py, ocr.py,
│   │                         # fields.py, history_table.py, snapshot.py, labels.yaml
│   ├── quality/              # validate.py, confidence.py, questions.py
│   ├── tariff/               # load.py, resolve.py, energy.py, fixed.py,
│   │                         # prorata.py, adjustments.py, taxes.py, rebuild.py
│   ├── checks/               # one file per rule group, registry.py
│   ├── usage/                # features.py, expected.py, unusual.py, weather.py
│   ├── hourly/               # adapted WattWise modules
│   ├── report/               # findings.py, explain.py, actions.py, pdf.py
│   ├── storage/              # database and file interfaces
│   └── pipeline.py           # Runs the steps in order
├── api/                      # FastAPI and workers (stage B)
├── config/
│   ├── tariffs/iesco/        # One file per notification
│   ├── adjustments/          # Fuel and quarterly, by month
│   ├── taxes/
│   └── thresholds.yaml
├── training/                 # download, clean, split, train, evaluate
├── synthetic/                # Independent bill and fault generator
├── data/                     # Not in Git
├── models/                   # Approved models and model cards
├── tests/                    # unit, tariff, contract, document, model, e2e, security
├── docs/
├── docker/
└── .github/workflows/
```

## 5. Key designs

### 5.1 Value with its source

```python
class Sourced(BaseModel, Generic[T]):
    value: T | None
    status: Literal["read", "confirmed", "calculated", "missing", "unclear"]
    confidence: float = Field(ge=0, le=1)
    page: int | None = None
    box: tuple[float, float, float, float] | None = None
    method: str | None = None
```

### 5.2 Tariff file

```yaml
id: iesco-sro-279-2026
utility: IESCO
notification: "S.R.O. 279(I)/2026"
source: https://www.iesco.com.pk/tariff-guide
retrieved: 2026-12-26
effective_from: null          # confirm from the notification
status: draft                 # draft -> approved (second person)
approved_by: null
residential_non_tou:
  energy_method: whole_usage_at_slab_rate   # confirm on real bills (OQ-2)
  unprotected:
    - {from: 1,   to: 100,  rate: "22.44", fixed_per_kw: "275"}
    - {from: 101, to: 200,  rate: "28.91", fixed_per_kw: "300"}
    - {from: 201, to: 300,  rate: "33.10", fixed_per_kw: "350"}
    # remaining slabs: SRS section 8.2
  protected:
    energy_method: previous_slab_benefit
    slabs:
      - {from: 1,   to: 100, rate: "10.54", fixed_per_kw: "200"}
      - {from: 101, to: 200, rate: "13.01", fixed_per_kw: "300"}
```

Draft tariffs work in tests and demos with a visible label. They cannot produce a high-severity finding.

### 5.3 Finding

```json
{
  "code": "LONG_CYCLE",
  "result": "fail",
  "severity": "high",
  "confidence": 0.97,
  "observed": {"units": 208, "days": 33, "energy_and_fixed": "7584.80"},
  "expected": {"units": 189, "carry_forward": 19, "energy_and_fixed": "2811.89"},
  "evidence": [{"field": "units", "page": 1, "box": [510, 400, 640, 440]}],
  "rule": "Consumer Service Manual 6.1.1.1(b)",
  "tariff_id": "iesco-sro-279-2026",
  "next_step": "Ask IESCO to apply 30-day pro-rata billing."
}
```

This is an example for a 2 kW home, not a real bill.

### 5.4 Confidence

- **Rule finding:** the lowest confidence among the fields it uses. Rules do not add certainty to weak readings.
- **Usage finding:** calibrated score from the training plan.
- **Overall score:** used only to route bills to review. The brief's weighted formula is a starting point, tuned on reviewed bills.

### 5.5 Database (stage B)

`tenants`, `users`, `consents`, `documents`, `bill_records`, `extracted_values`, `history_months`, `tariffs`, `adjustments`, `analyses`, `findings`, `reviews`, `labels`, `model_versions`, `audit_events`.

Personal details sit in a separate encrypted table. Every table with user data carries a tenant ID enforced by the database. Bill records and audit events are added to, never overwritten, except when a user's data is deleted.

### 5.6 API (stage B)

| Method and path | Purpose |
|---|---|
| `POST /v1/analyses` | Start with a bill and optional files; returns an ID |
| `GET /v1/analyses/{id}` | Status and progress |
| `GET /v1/analyses/{id}/report` | Findings |
| `GET /v1/analyses/{id}/questions` | Unclear fields |
| `POST /v1/analyses/{id}/answers` | Confirm a field |
| `GET /v1/analyses/{id}/pages/{n}` | Bill page, with access check |
| `DELETE /v1/analyses/{id}` | Delete everything for this analysis |
| `POST /v1/reviews` | Reviewer decision |
| `POST /v1/batches` | Utility batch |

## 6. Phases

### Phase 0: Set up and confirm facts

| Task | Detail |
|---|---|
| 0.1 | Approve decisions D1 to D5 in the SRS |
| 0.2 | Copy WattWise into this folder; create the repository; set `.gitignore` for data, bills and secrets |
| 0.3 | **Fix the scikit-learn block** (section 7) and run the existing tests |
| 0.4 | Collect consented bills; record consent; store them outside Git |
| 0.5 | Answer OQ-2, OQ-3 and OQ-4 from those bills |
| 0.6 | Email LUMS about commercial use; submit the PRECON form |
| 0.7 | Save official notices with date and hash; look for later tariff changes |

**Exit:** the original app runs here, at least 5 real bills are available, and the tariff questions are answered or listed as open.

### Phase 1: Bill record and tariff engine

| Task | Detail |
|---|---|
| 1.1 | Schemas with sources, versions and decimal money |
| 1.2 | Tariff loader, date selection and approval status |
| 1.3 | Energy, fixed charge and pro-rata calculations |
| 1.4 | Adjustments and taxes, each marked verified or not |
| 1.5 | Bill rebuild with a line-by-line comparison |
| 1.6 | Rule registry: pass, fail, cannot check |
| 1.7 | Checks FR-20 to FR-29 |

**Exit:** T01 to T15 and P01 to P04 pass; three hand-entered real bills rebuild correctly, or every difference is explained.

### Phase 2: Read digital bills

| Task | Detail |
|---|---|
| 2.1 | Upload validation, hash, private storage, consent |
| 2.2 | Embedded text and positions |
| 2.3 | IESCO layout detection using labels, not fixed positions |
| 2.4 | Label dictionary in English and Urdu |
| 2.5 | Charges, readings and **12-month history table** |
| 2.6 | Cross-checks that catch a wrong label |
| 2.7 | Synthetic bill generator, separate from the engine |

**Exit:** NFR-02 is met on development bills; one real PDF goes from upload to correct findings.

### Phase 3: Clone the website

| Task | Detail |
|---|---|
| 3.1 | Keep the theme; split tabs into files |
| 3.2 | Four upload sections with "what this unlocks" |
| 3.3 | Connect all eight tabs as in SRS section 7 |
| 3.4 | Bill Evidence tab with highlighted fields |
| 3.5 | One-question confirmation screen |
| 3.6 | PDF and CSV downloads |
| 3.7 | Remove every pound sign, London reference and old score |

**Exit:** screenshots match the original style; journeys E01, E02, E05, E06, E07 and E10 pass.

### Phase 4: Train the usage models

Follow the [training plan](03-TRAINING-PLAN.md).

| Task | Detail |
|---|---|
| 4.1 | Download, clean and remove the duplicate homes |
| 4.2 | Lock the 9 test homes |
| 4.3 | Baselines, M1, feature tests |
| 4.4 | M2 limits and calibration |
| 4.5 | Next-month bill with slab warning |
| 4.6 | Weather service with saved copies and an offline fallback |
| 4.7 | Model card; real numbers on the Model Performance tab |

**Exit:** M1 and M2 gates pass on locked homes, or the claims are narrowed.

### Phase 5: Photos and meter snapshots

| Task | Detail |
|---|---|
| 5.1 | Page detection, straightening, shadow and noise removal |
| 5.2 | Compare OCR engines on real bills |
| 5.3 | Snapshot detection, digits and register code |
| 5.4 | Snapshot check with an "unclear" result |
| 5.5 | Calibrate confidence and set the review limit |
| 5.6 | Optional meter photo upload |

**Exit:** NFR-03 is met on development photos; wrong-but-confident values are at or below 1%.

### Phase 6: Older bills and meter files

| Task | Detail |
|---|---|
| 6.1 | Link bills from one meter; check continuity, billing days and carried units |
| 6.2 | Meter file import with clear column mapping |
| 6.3 | Retrain hourly anomaly and forecast models |
| 6.4 | Enable Live Monitor, heatmap and hourly forecast |

**Exit:** E03 and E04 pass; M4 gates pass.

### Phase 7: Test and prepare the pitch

| Task | Detail |
|---|---|
| 7.1 | Open the locked real bills once and record results |
| 7.2 | Urdu report; user test with at least 8 people |
| 7.3 | Security, performance and recovery tests for stage A |
| 7.4 | Demo with synthetic or fully anonymised bills |
| 7.5 | Pitch pack: problem, live demo, measured results, limits, pilot request |

**Exit:** SRS section 12 is satisfied.

### Phase 8: Utility pilot (after a signed agreement)

| Task | Detail |
|---|---|
| 8.1 | API, queue, PostgreSQL, encrypted storage |
| 8.2 | Sign-in, roles, tenant separation, audit log |
| 8.3 | Reviewer screen and batch upload |
| 8.4 | Monitoring, backups, restore test, runbook |
| 8.5 | Approved data connection: file transfer, view or API |
| 8.6 | Silent pilot, expert review, first confirmed labels |

**Exit:** pilot report agreed by both sides.

### Phase 9: Grow

Other DISCO layouts, commercial and industrial bills, net billing, M5 once enough labels exist, and Next.js or Kubernetes if needed.

### Order of work

```text
Phase 0 -> 1 -> 2 -> 3 -> 7 -> 8 -> 9
           |    |         ^
           |    +-> 5 ----+
           +-> 4 -> 6 ----+
```

Phase 4 needs only public data, so it can run beside phases 2 and 3.

## 7. scikit-learn on this computer (solved)

Windows Application Control blocked a file in scikit-learn 1.10.0. Version 1.9.1, which the original app pins, works: it trains and predicts here. Keep the pin, and test any upgrade before accepting it. No security setting was changed.

## 8. Development workflow

- One branch and pull request per task group; no direct changes to main.
- Every pull request runs formatting, type checks, unit, tariff, contract and fast document tests in parallel.
- Before a release, the full document, model, end-to-end and security sets run.
- Package versions are locked. Images and models are identified by hash.
- Release order: build, test, staging, approval, production. The previous version stays ready.
- Changes to a tariff file need a second approver and a link to the official notice.

**A task is done when** its code, tests, documentation and error messages are complete, no personal data is exposed, and the requirement table is updated.

## 9. Operating procedures

| Procedure | Steps |
|---|---|
| New tariff | Save notice, add file, add edge cases, second approval, release, re-run affected bills if required |
| Monthly adjustments | Check NEPRA notices, enter rate and month, approve |
| New bill layout | Collect consented samples, add labels, test all old layouts, release |
| Wrong finding reported | Hide the check if serious, reproduce, add a test, fix, tell affected users |
| Data incident | Contain, record, inform the partner under the agreement, fix, review |
| Model rollback | Restore the previous approved version and record why |

## 10. Risks

| Risk | Chance | Impact | Response |
|---|---|---|---|
| Too few real bills | High | High | Start collecting now; do not claim real accuracy until tested |
| Billing days not printed | Medium | High | Ask one question, or use an older bill |
| Our reading of the slab rule is wrong | Medium | High | Confirm on three real bills before approval |
| Tariff or tax rules change | High | High | Dated files, approval, "cannot check" |
| Photos misread | High | High | Confidence limits, cross-checks, confirmation |
| Too many false alarms | High | High | "Unusual" wording; severity needs rule support |
| Only 59 homes | Certain | Medium | Simple models, held-out homes, PRECON, pilot data |
| Dataset cannot be used commercially | Medium | High | Written permission; replace with partner data |
| Utility sees the product as criticism | Medium | High | Pitch as checking before bills are issued; neutral wording |
| Personal data leak | Low | Very high | Local reading, encryption, deletion, tests |
| Scope grows too fast | High | Medium | IESCO A-1 first; phase exits |

## 11. Costs to expect

Stage A uses free software and a normal computer. Possible later costs: hosting, a PyMuPDF licence if chosen, a GPU for OCR tuning, an outside security test, legal advice and reviewer time. Get quotes before the pilot proposal.

## 12. What we need from you

| # | Item | Blocks |
|---|---|---|
| 1 | D1 approved; confirm D2 to D5 (recommended choices are assumed) | Phases 3 and 7 |
| 2 | 5 real bills to start, then 20 to 30, with each owner's consent | Phases 1, 2 and 5 |
| 3 | scikit-learn block: solved, nothing needed | None |
| 4 | Email to LUMS and the PRECON form | Commercial use |
| 5 | Choice of first utility | Phase 7 |

Hide names, addresses and reference numbers on bills if you prefer, but keep readings, dates, load, tariff, history and charges visible.

## 13. First steps after approval

1. Copy the existing app here and run its tests.
2. Build the bill record and tariff engine with the 19 fixed test cases.
3. Clean REWDP and lock the test homes.
4. Read the first real bill from start to finish.
