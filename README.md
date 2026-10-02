# Requirements for a state "ER wait times" dashboard

A state health department wants a public dashboard of emergency department waits. Three people would use it:
- **A parent deciding tonight** which ER to take a feverish child to.
- **An ED medical director** checking how their department compares.
- **A state analyst** watching access and behavioural-health care.

The obvious data source is CMS's hospital quality release. This project measures what that data can and cannot
support for each of them. From that it writes the dashboard's requirements, each traced to its evidence, and
records the tempting requirements the data rules out.

Build log: https://mrrishit909.github.io/projects/er-wait-requirements/

This is an independent portfolio project: no state commissioned it and no stakeholders were interviewed. The personas
are illustrative, and the targets are proposals.

## Data

CMS Provider Data Catalog, *Timely and Effective Care – Hospital* (`yv7e-xc69`, July 2026 release): 4,658 hospitals'
emergency department measures. The *Footnote Crosswalk* (`y9us-9xdf`) explains why values are missing.

| Measure | What it is |
|---|---|
| OP-18b | median minutes from arrival to departure, patients sent home |
| OP-18c | the same, psychiatric and mental-health patients |
| OP-22 | share who left before being seen |
| EDV | ED volume category |

## Steps

| Step | File | What it does |
|---|---|---|
| 1 | `download.py` | the two CMS files |
| 2 | `evidence.py` | coverage and reasons for missing values; release lag; waits by volume; psychiatric gap; left-unseen spread; states |
| 3 | `requirements.yaml`, `spec.py` | the requirements; `spec.py` checks every cited figure and writes `docs/requirements.md` and the traceability matrix |
| 4 | `check.py` | the evidence recomputed in plain Python from the raw file |
| 5 | `charts.py` | charts |

## What the data shows

**It is old.** The ED stay measures cover October 2024 to September 2025 and were published 295 days after that period
ended, so they are 12 months old today. Left-without-being-seen and volume cover calendar 2024 and took 568 days, so
they are 21 months old. Nothing here can tell the parent where to go tonight.

![latency](charts/01_latency.png)

**Size matters.** Median ED stays by volume category:

| Volume | Median stay |
|---|---|
| low | 120 min |
| medium | 166 min |
| high | 191 min |
| very high | 192.5 min |

![volume](charts/02_volume.png)

**Psychiatric patients wait longer.** Their median is 247 minutes against 148 overall. At the same hospital they wait
a median 83 minutes longer, and at 22.3% of the 3,023 hospitals with both figures, at least twice as long.

![psych](charts/03_psych.png)

**Many blanks, for different reasons.**
- 577 hospitals have no median stay.
- 1,635 have no psychiatric figure, including 1,004 with too few psychiatric patients.
- 172 are not in the CMS programmes that publish these measures.

![missing](charts/04_missing.png)

## Requirements

`docs/requirements.md` has each requirement in full: problem, statement, Given/When/Then acceptance criteria, proposed
target and evidence.

| ID | Priority | Requirement |
|---|---|---|
| REQ-01 | Must | A live feed from participating EDs for "where should I go now" (CMS data is 12 months old) |
| REQ-02 | Must | Compare a hospital only with hospitals of its volume category |
| REQ-03 | Should | Show psychiatric patients' ED time separately, with the gap |
| REQ-04 | Must | Say why a value is missing, from CMS's footnote |
| REQ-05 | Must | Label every figure with its period; never combine periods |
| REQ-06 | Should | Show left-without-being-seen as a rate, flagging the top 10% (4% or more) |
| REQ-07 | Could | A state comparison view (105 minutes in North Dakota to 241 in Maryland) |

**Rejected:**
- **A national league table of ER waits.** It would rank size, not performance.
- **Head-CT timeliness (OP-23) as a headline measure.** 68.0% of hospitals have no value.

![traceability](charts/05_traceability.png)

## The checks

`spec.py` refuses to build the document if:
- a cited figure differs from its results file;
- a number in a problem statement isn't cited;
- an acceptance criterion is neither a scenario nor a threshold.

Reused from the SF 311 project, it also caught a bug in itself here: it read 192.5 as 192. `check.py` recomputes the
coverage, the volume medians, the psychiatric gap and the release lag in plain Python from the raw CMS file.

## Not done

- No interviews, usability testing or prototype; the personas are illustrative.
- No live-feed design beyond the requirement (REQ-01); its feasibility depends on hospitals.
- Medians of hospital medians are not patient-weighted.
