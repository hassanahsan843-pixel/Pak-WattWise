# Phase 0: Status and what is needed

Updated 26 December 2026

| Task | Status |
|---|---|
| 0.1 Decisions | D1 approved: one required bill, three optional uploads. D2 to D5 use the recommended choices until you say otherwise |
| 0.2 Project set-up | Done. Original WattWise history kept, on branch `phase-0-setup` |
| 0.3 scikit-learn and existing app | Done. 1.9.1 works; 16 of 16 original tests pass; the app runs with all 8 tabs |
| 0.4 Real bills | **Waiting for you** |
| 0.5 Slab rule, previous date, protected status | Waiting for real bills |
| 0.6 LUMS permission and PRECON form | **Waiting for you** |
| 0.7 Official notices | Mostly done. Nine documents saved with hashes in `data/reference/official`. Missing: gazette text of SRO 279(I)/2026 with its start date, and tax rules |

**Exit not yet reached:** at least 5 real bills are needed.

Run the original app:

```powershell
.venv\Scripts\python.exe -m streamlit run app/app.py
```

## Bills to collect

Put files in `data/private/bills/`. Git ignores this folder.

Best first five (IESCO homes if possible):

1. Protected home, under 200 units
2. Unprotected home, 201 to 300 units
3. Unprotected home, over 300 units
4. Two bills in a row from the same home
5. A December 2026 bill, which should show the new fuel and quarterly charges

Original PDFs are best. Also take a phone photo of at least two. Keep visible: readings, dates, load, tariff, meter snapshot, 12-month history and all charges. Names, addresses and reference numbers may be covered.

**Consent message for each owner**

> I agree that my electricity bill may be used to build and test WattWise. It will be stored privately, not published, and deleted if I ask. ☐ I also agree to its use, without my name, address or reference number, for training.

## Draft email to LUMS

> Subject: Permission to use the REWD-P dataset
>
> Hello, we are building WattWise, a tool that helps Pakistani consumers check their electricity bills. We would like to train usage models on the REWD-P dataset, with credit to LUMS. Please confirm the dataset's licence, and whether it allows commercial use and sharing of trained models. Thank you.

PRECON requires the form linked on its [LUMS page](https://web.lums.edu.pk/~eig/precon.html). It asks for your own details, so please complete it yourself.
