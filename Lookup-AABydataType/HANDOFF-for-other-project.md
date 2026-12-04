# Handoff: the AA-by-data-type lookup changed layout (2026-11-30)

This file is for the project that reads `pdr_inventory.lookup_aa_by_data_type`.
The table now has a different shape. Queries and scripts written against the old columns will break.

## What changed

**Before (wide):** one row per facility, one column per data type.
Columns: `qe, hospital_name, nys_facility_id, ccd_aa, trn_aa, lab_aa, adt_aa, aa_status, legacy_cutover_date`.
A facility that changed AA had a second row with the other columns blank.

**Now (long):** one row per `qe / facility / data type / assigning authority`.

| Column | Meaning |
|---|---|
| `qe` | QE name as in Salesforce (Healthix, Hixny, Bronx RHIO, HealtheConnections, HEALTHeLINK, Rochester RHIO) |
| `hospital_name` | Hospital name |
| `nys_facility_id` | NYS facility ID (HIFSS ID) |
| `data_type` | `CCD`, `TRN`, `LAB` or `ADT` |
| `assigning_authority` | The AA that carries that data type for that facility |
| `start_date` | First date this AA carried the data type (`YYYY-MM-DD`). Blank = unknown or since the beginning. |
| `end_date` | Last date this AA carried the data type. Blank = still in use. |

All columns are strings. Blank values are empty strings, not NULL. Use `nullif(end_date, '')`.

Why: a facility can now have an old and a new AA for the same data type, each with its own dates.
Example, Mount Sinai Brooklyn (1324):

| data_type | assigning_authority | start_date | end_date |
|---|---|---|---|
| CCD | MSMC | | |
| CCD | BIKH | | 2026-08-03 |
| ADT | BIKH | | |

4,550 rows today.

## Where it lives

- S3: `s3://pdr-nyec-local/Lookup-AABydataType/UnifiedHospitalAALookup.csv`
- Athena: `pdr_inventory.lookup_aa_by_data_type` (database `pdr_inventory`, account 220065406231)
- Table definition and comments: `Lookup-AABydataType/makeTableAAByDataType.sql` in the SQLForS3InventoryOfPDR repo

## Rules

1. **There is exactly one file in that S3 folder, always.** Athena reads every file in the folder, so a second file doubles the rows. Don't add files there.
2. **S3 is the only source of truth.** Don't keep a local copy of the CSV and read from it. Read from S3 or query the Athena table.
3. **Don't edit the file from this project.** Changes go through the owner of the lookup (Michael Berger), who replaces the one file. The bucket has no versioning, so a dated backup is kept first in `s3://pdr-nyec-local/Lookup-AABydataType-BACKUPS/`.
4. Match AAs case-insensitively: `upper(x.aa) = upper(l.assigning_authority)`.
5. **When a CCD AA is unknown, it is set to the ADT AA.** This is the owner's standing rule for the lookup.

## How to rewrite old queries

| Old | New |
|---|---|
| `JOIN lookup l ON upper(aa) = upper(l.ccd_aa)` | `JOIN lookup l ON upper(aa) = upper(l.assigning_authority) AND l.data_type = 'CCD'` |
| `l.aa_status = 'current'` | `nullif(l.end_date, '') IS NULL` |
| `l.aa_status = 'legacy'` | `nullif(l.end_date, '') IS NOT NULL` |
| `l.legacy_cutover_date` | `l.end_date` |
| "all AAs a facility ever used for CCDs" | see query A below |

**A. Every AA ever used for CCDs, by facility**
```sql
SELECT nys_facility_id, hospital_name,
       array_join(array_agg(assigning_authority ORDER BY assigning_authority), ', ') AS ccd_aas
FROM pdr_inventory.lookup_aa_by_data_type
WHERE data_type = 'CCD'
GROUP BY 1, 2;
```

**B. AAs valid on a given date**
```sql
SELECT * FROM pdr_inventory.lookup_aa_by_data_type
WHERE data_type = 'CCD'
  AND (nullif(start_date, '') IS NULL OR date '2026-07-01' >= date(start_date))
  AND (nullif(end_date,   '') IS NULL OR date '2026-07-01' <= date(end_date));
```

**C. Rebuild the old wide shape as a view, if a script needs it**
```sql
SELECT qe, nys_facility_id,
  array_join(array_distinct(array_agg(IF(data_type = 'CCD', assigning_authority))), ', ') AS ccd_aas,
  array_join(array_distinct(array_agg(IF(data_type = 'TRN', assigning_authority))), ', ') AS trn_aas,
  array_join(array_distinct(array_agg(IF(data_type = 'LAB', assigning_authority))), ', ') AS lab_aas,
  array_join(array_distinct(array_agg(IF(data_type = 'ADT', assigning_authority))), ', ') AS adt_aas
FROM pdr_inventory.lookup_aa_by_data_type
GROUP BY 1, 2;
```
A facility with two AAs for one data type comes back as `'BIKH, MSMC'` in one cell, so split it before joining.

## Things to know about the data

- **A facility can have several AAs for one data type.** To find all of a facility's data, search every AA listed for that data type, old and new. About 235 facility/data-type pairs have more than one (mostly HEALTHeLINK, HealtheConnections and Rochester, where old numeric codes sit beside newer named codes).
- **No row for a data type = no AA is expected to carry it.**
- **Shared (system) AAs** (NYCHH, NYPRES, NYUMC, CHSLI, MSMC, OBHS, MSKCC, STONYBROOK, and also LIJMC and WHMC for the Salesforce-only Healthix clinics below) appear on many facilities. Their data can't be split by hospital. Don't add a shared AA's counts across facilities.
- **Hixny** files CCDs under `<AA>DOC` (for example `MIBDOC` for `MIB`). The file already lists the DOC AA as the CCD row, so no DOC hard-coding is needed.
- **`end_date`** on an old AA is the last document date seen under it, taken from the date in the S3 key, as of the 2026-11-23 inventory snapshot. Only the six Mount Sinai satellites (BIKH, MSHQ, RVTH, STLH, MSSN, MSNYEE) have one today, all 2026-08-03.
- **`start_date` is blank everywhere** for now.
- **Only Mount Sinai has old AAs listed.** Other Healthix hospitals whose CCDs moved from their own AA to a system AA (NYC H+H, NewYork-Presbyterian, NYU, Catholic Health) don't yet list their old own-AA CCDs.

- **HealtheConnections lists both old and new codes (2026-11-30).** HealtheConnections moved from numeric AAs (for example `1838`) to letter AAs (for example `MONTE-WP`) around 2026-03-30. Each of its 58 facilities now has the old numeric AAs and the new letter AAs, for all four data types, so a query finds data on either. The old numeric rows carry an `end_date` (2026-03-16, 03-17 or 03-30), the last date a document appears under that code. Numeric codes with no documents in PDR have a blank `end_date`. ADT counts (`lookup_adt_counts`) use the letter codes, so ADT rows list those too. New codes come from `ShowingHECOldAndNewAANames.csv` (active codes where there are any) and, for ADT, from `lookup_adt_counts`.

### Healthix rows added on 2026-11-30 (CCD AA unknown = ADT AA)

- **22 CCD rows** for hospitals in Healthix's 11/23 mapping that had no CCD AA: the Northwell hospitals, HSS and Calvary. Each CCD AA equals the hospital's ADT AA. Hospitals with two ADT AAs got both. Northwell hospitals and HSS began sending CCDs on those AAs on 2026-11-24.
- **96 rows (ADT and CCD)** for 28 HIFSS IDs that Salesforce lists for Healthix hospitals but Healthix's mapping does not include (mostly Northwell and Wyckoff extension clinics, plus Maimonides Medical Center, Kingsbrook, Rockefeller, Mount Sinai Beth Israel, South Nassau off-campus ED, Northwell Greenwich Village and NYU Langone Tisch). Their Salesforce AA code is the only AA known, so it is used as the ADT AA and the CCD AA. TRN and LAB rows were not added.
- Healthix now has 103 distinct HIFSS IDs in the lookup, which matches the Salesforce count of Healthix IDs with organization type "Article 28 - Hospital".
- Northwell's system-level sources `NPP` and `NSLIJHS` send a large share of CCDs but are not in the lookup.

## What to do in the other project

Paste this to the other Kiro:

> The lookup `pdr_inventory.lookup_aa_by_data_type` changed layout on 2026-11-30. It is now one row per qe / facility / data type / assigning authority, with `data_type`, `assigning_authority`, `start_date` and `end_date` columns. The columns `ccd_aa`, `trn_aa`, `lab_aa`, `adt_aa`, `aa_status` and `legacy_cutover_date` no longer exist. Read `Lookup-AABydataType/HANDOFF-for-other-project.md` (attached, or in the SQLForS3InventoryOfPDR repo).
>
> Do this:
> 1. Search this project for every use of the old columns and for any local copy of `UnifiedHospitalAALookup.csv`.
> 2. Rewrite each query or script for the new layout, using the table in the handoff file. Read the lookup from S3 or Athena only; remove any local copy.
> 3. For each rewritten query, run the old logic and the new logic side by side on one sample (one QE, one date range) and confirm the same sources and counts come back. Tell me about any difference.
> 4. Do not edit the S3 file or the Athena table. If the lookup needs a change, tell me.
> 5. List every file you changed and anything you couldn't convert.
