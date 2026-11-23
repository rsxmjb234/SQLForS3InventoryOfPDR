# IT-13005: Daily Automated Salesforce Export of Hospital Assigning Authorities to S3

**Jira:** [IT-13005](https://nyec.atlassian.net/browse/IT-13005)
**Related ticket:** [IT-12790](https://nyec.atlassian.net/browse/IT-12790) (same pattern, Verato AA export)
**Status:** Backlog
**Priority:** Medium
**Reporter:** Michael Berger

---

## Objective

Set up a daily automated Salesforce export of the Hospital Assigning Authorities reference table and deliver it to S3. This is the same pattern as the Verato AA export (IT-12790), but for the Salesforce hospital data.

Today this file is uploaded manually via a Python script (`FixSFDCExport.py`). This ticket replaces that manual process with an automated daily Salesforce export directly to S3.

---

## S3 Destination

- **Bucket:** `pdr-nyec-local`
- **Prefix:** `Lookup-Hospital assigning Authorities/`
- **Full path:** `s3://pdr-nyec-local/Lookup-Hospital assigning Authorities/`

---

## Critical Requirement: Exactly ONE File

**There must be exactly one CSV file in this S3 folder at all times.**

An AWS Athena external table (`pdr_inventory.lookup_hospital_assigning_authorities`) reads this folder. Athena treats every file in the folder as part of the table. If multiple files exist, Athena concatenates them all and returns duplicate/incorrect data.

The job must:

1. Delete all existing objects under the prefix
2. Write exactly one new CSV file
3. Never leave partial or temporary files in the folder

---

## Required CSV Schema

The export must be a CSV with a header row. Column order matters — it must match the order below exactly. All fields are treated as strings by Athena (OpenCSVSerde).

### Columns 1–17 (from Salesforce)

| # | Column Name | Description |
|---|---|---|
| 1 | `NYS-Facility ID` | NYS facility identifier (e.g. `1164`) |
| 2 | `SHIN-NY ID` | SHIN-NY identifier (e.g. `FS000001164`) |
| 3 | `Organization Status` | e.g. `Active` |
| 4 | `QE Participation Status` | e.g. `Active` |
| 5 | `Participating` | e.g. `1` |
| 6 | `Organization Type` | e.g. `Article 28 - Hospital` |
| 7 | `Organization Description` | e.g. `Hospital` |
| 8 | `Organization Name` | e.g. `BronxCare Hospital Center` |
| 9 | `QE Name` | Qualified Entity name (e.g. `Bronx RHIO`) |
| 10 | `Record Type` | e.g. `Assigning Authority` |
| 11 | `Code` | The assigning authority code (e.g. `BXLEB`, `MMC`) |
| 12 | `Code Status` | e.g. `Active` |
| 13 | `Code Deactivation Date` | Date if deactivated, otherwise blank |
| 14 | `Code Level` | Code level, may be blank |
| 15 | `Code Level Description` | Description of code level, may be blank |
| 16 | `OID Feed Type` | OID feed type, may be blank |
| 17 | `Code Notes` | Free-text notes, may be blank |

### Column 18: SCALER_SIZE (Hospital Size Tier)

| # | Column Name | Description |
|---|---|---|
| 18 | `SCALER_SIZE` | Hospital size tier, integer `1`–`10` (see definition below) |

Per Hiral Patel, their team uses **Medicaid discharges** to estimate hospital size for funding purposes. We want to adopt this same methodology for the `SCALER_SIZE` column.

#### SCALER_SIZE Percentile Definition

Rank all Article 28 hospitals by their annual Medicaid discharge volume, then assign a tier 1–10 based on which percentile bucket they fall into:

| SCALER_SIZE | Percentile Range | Meaning |
|---|---|---|
| 1 | 0th – 10th percentile | Smallest 10% by Medicaid discharges |
| 2 | 10th – 20th percentile | |
| 3 | 20th – 30th percentile | |
| 4 | 30th – 40th percentile | |
| 5 | 40th – 50th percentile | |
| 6 | 50th – 60th percentile | |
| 7 | 60th – 70th percentile | |
| 8 | 70th – 80th percentile | |
| 9 | 80th – 90th percentile | |
| 10 | 90th – 100th percentile | Largest 10% by Medicaid discharges |

#### How We Use These Tiers in Reporting

Downstream, we group the 10 tiers into three reporting bands:

- **Small** (SCALER_SIZE 1–3) = bottom 30% of Medicaid discharges
- **Medium** (SCALER_SIZE 4–7) = middle 40% of Medicaid discharges
- **Large** (SCALER_SIZE 8–10) = top 30% of Medicaid discharges

This lets us verify that large hospitals are submitting proportionally more clinical data to PDR than small ones, and flag outliers in either direction.

#### SCALER_SIZE Rules

- Value must be an integer 1–10 (string representation is fine; Athena casts it)
- Hospitals with no Medicaid discharge data: leave `SCALER_SIZE` blank (empty string), **not** zero
- The percentile ranking should be recalculated with each export run so tiers stay current as discharge volumes change
- If `SCALER_SIZE` cannot be included in the initial release, the 17-column export (without it) is still valuable — we can add it later. But including it from the start eliminates the manual post-processing step entirely.

---

## CSV Format Details

- Comma-delimited, double-quote enclosed fields
- First row must be the header row with the column names listed above
- UTF-8 encoding
- All fields are treated as strings by Athena (OpenCSVSerde)

---

## Schedule

Daily automated run. The exact time is flexible but it should complete before business hours (Eastern).

---

## Sample Data

```csv
NYS-Facility ID,SHIN-NY ID,Organization Status,QE Participation Status,Participating,Organization Type,Organization Description,Organization Name,QE Name,Record Type,Code,Code Status,Code Deactivation Date,Code Level,Code Level Description,OID Feed Type,Code Notes,SCALER_SIZE
1164,FS000001164,Active,Active,1,Article 28 - Hospital,Hospital,BronxCare Hospital Center,Bronx RHIO,Assigning Authority,BXLEB,Active,,,,,,6
1168,FS000001168,Active,Active,1,Article 28 - Hospital,Hospital,MONTEFIORE MEDICAL CENTER-WAKEFIELD HOSPITAL,Bronx RHIO,Assigning Authority,MMC,Active,,,,,,9
```

---

## Athena Table Definition (for reference)

This is the Athena DDL that reads the S3 folder. The export must produce data compatible with this table:

```sql
CREATE EXTERNAL TABLE lookup_hospital_assigning_authorities (
  nys_facility_id string,
  shin_ny_id string,
  organization_status string,
  qe_participation_status string,
  participating string,
  organization_type string,
  organization_description string,
  organization_name string,
  qe_name string,
  record_type string,
  code string,
  code_status string,
  code_deactivation_date string,
  code_level string,
  code_level_description string,
  oid_feed_type string,
  code_notes string,
  scaler_size string
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
  'separatorChar' = ',',
  'quoteChar' = '"',
  'escapeChar' = '\\'
)
STORED AS TEXTFILE
LOCATION 's3://pdr-nyec-local/Lookup-Hospital assigning Authorities/'
TBLPROPERTIES ('skip.header.line.count' = '1');
```

---

## Acceptance Criteria

1. A single CSV file appears daily in `s3://pdr-nyec-local/Lookup-Hospital assigning Authorities/`
2. The folder never contains more than one file
3. The CSV has a header row and 18 columns in the exact order specified above
4. All current Article 28 hospitals from Salesforce are included
5. `SCALER_SIZE` is populated using Medicaid discharge percentile tiers (1–10)
6. The Athena table `pdr_inventory.lookup_hospital_assigning_authorities` returns correct, non-duplicated data after the export runs
