# RecallDesk | Hospital device recall intake

**Can a hospital supply team open fewer administrative cases while keeping every product visible?** This retrospective study uses public FDA enforcement reports from 2021–2025. No generated notices, patient records or invented hospital inventories are included.

[Dashboard file](dashboard.html) · [Monthly workload](monthly.csv) · [Event queue](queue.csv) · [SQL model](model.sql) · [Data source](https://open.fda.gov/apis/device/enforcement/)

![Review dashboard with monthly workload and event search](preview.png)

## Decision for the supply chain director

Pilot a shared case header for products reported under the same FDA event on the same date. Require a separate check for every product. In September 2024, the busiest month by notices, **506 product notices mapped to 83 cases**. An intake team could enter shared event information once and still review all 506 products.

| Five-year measure | Result |
|---|---:|
| Product-level source records | 13,274 |
| Event and date combinations | 4,621 |
| Cases involving multiple notices | 1,613 |
| Cases with at least one Class I notice | 469 |
| Potential case setups avoided vs. one per notice | 8,653 (65.2%) |

The comparison assumes one case per source row in the baseline. Actual hospital processes and inventory exposure are unknown. The national dataset cannot establish local savings, actual receipt times, patient impact or staffing needs.

**Try it.** Download dashboard.html and open it in a browser. Search for 92373 to inspect 123 Class I records in one event. Reset and select Data exceptions. Two groups appear, with 96 total records because the filter keeps sibling notices visible. Only two rows are flagged. Expand event 94520 to see why a single classification per event would lose information.

## How the pipeline works

~~~mermaid
flowchart LR
 A[openFDA ZIP] --> B[CSV snapshot + checksum]
 B --> C[Python validation]
 C --> D[TF-IDF + K-means]
 D --> E[(SQLite notices)]
 E --> F[SQL queue and monthly views]
 F --> G[CSV exports]
 D --> H[Offline dashboard]
~~~

1. **Extract.** extract.py checks the bulk export record count, selects seven fields and filters by FDA report date. The 40,821-row archive is excluded from Git. manifest.json records the source URL, update date and SHA-256 hashes. The included CSV permits offline replay.
2. **Validate.** pipeline.py checks the snapshot fingerprint, normalizes whitespace and dates, rejects duplicate nonblank recall IDs and checks event keys and firms. One record lacks a product description. Another lacks a recall number and is unclassified. Both remain visible. Source row is the one-based CSV record position, excluding the header.
3. **Explore text.** Each event contributes one document of distinct recall reasons. TF-IDF downweights common terms. K-means produces ten exploratory clusters named by their four highest-weight terms. Three documents had no retained terms. Some clusters are generic. Use these keywords for discovery only. Validate against analyst labels before considering routing. Case grouping always uses official identifiers.
4. **Model.** SQLite notice stores one source record with report date, event ID, recall number, firm, classification, product description, reason, topic and exception flag. The queue view counts notices for each event and date. Monthly aggregates by report month. A later bulletin would create another case. Two events span multiple classifications.
5. **Publish.** Row totals, case counts, 60 months and database integrity must reconcile before output. The dashboard embeds all rows for offline review. GitHub Actions rebuilds the snapshot on push or pull request and attaches the report after tests pass.

## Reproduce locally

From the project directory using Python 3.12 in a virtual environment, run

~~~bash
python -m pip install -r requirements.txt
python pipeline.py
python -m unittest -v
~~~

Open dashboard.html, or run `python -m http.server 8000 --bind 127.0.0.1` and visit http://127.0.0.1:8000/dashboard.html. Inspect reviews.db with any SQLite client.

~~~sql
SELECT month, notices, cases, extra_setups
FROM monthly ORDER BY extra_setups DESC LIMIT 5;

SELECT event_id, classification, COUNT(*) AS products
FROM notice WHERE event_id IN ('93222','94520')
GROUP BY event_id, classification;
~~~

## Operations and controls

- For a source refresh, work in a separate checkout. Run `python extract.py` with curl and several GB of available memory. It reuses raw/fda.zip when present. Move the archive aside to fetch again. Check the current [bulk catalog](https://api.fda.gov/download.json) if partition names change. The study window remains fixed.
- A checksum mismatch can indicate changed line endings or a modified file. Restore the committed snapshot and manifest together. For schema or duplicate failures, inspect the source before retrying. Never silently drop a product. Keep the last verified dashboard until all checks pass.
- Snapshot tests deliberately pin observed counts. Review upstream corrections, compare affected IDs and document changes before updating expected values and the preview. K-means labels can shift when retrained.
- For a hospital pilot, compare both workflows in parallel for four weeks. Measure minutes per case, time to first review, unresolved products and missed matches. Stop the pilot if a product disappears. Local inventory, lot identifiers and manufacturer notices are required before assessing exposure.

**Source and scope.** [openFDA device enforcement](https://open.fda.gov/apis/device/enforcement/) · [License](https://open.fda.gov/license/) · [Terms](https://open.fda.gov/terms/). Independent historical analysis. FDA has not endorsed this project. Do not use openFDA for medical decisions or this demo for operational recall clearance.
