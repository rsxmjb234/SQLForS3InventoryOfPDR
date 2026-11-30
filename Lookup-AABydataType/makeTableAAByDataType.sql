/*
Make table for the AA-by-data-type lookup (the single source of truth for which
assigning authority (AA) carries each data type for every facility).

- Data lives in S3: s3://pdr-nyec-local/Lookup-AABydataType/  (keep exactly ONE file there)
  Athena reads every file in the folder, so a second file would double the rows.
- File name: UnifiedHospitalAALookup.csv   (header row, UTF-8, comma separated)
- All fields are strings (OpenCSVSerde). Blank = empty string.

LAYOUT (changed 2026-11-30): one row per qe / facility / data type / assigning authority.
  qe                   QE name as in Salesforce (Healthix, Hixny, Bronx RHIO, ...)
  hospital_name        hospital name
  nys_facility_id      NYS facility ID (HIFSS ID)
  data_type            CCD, TRN, LAB or ADT
  assigning_authority  the AA that carries that data type for that facility
  start_date           first date this AA carried the data type (YYYY-MM-DD). Blank = unknown / since the beginning.
  end_date             last date this AA carried the data type (YYYY-MM-DD). Blank = still in use.

How to read it:
- A facility can have several AAs for the same data type (an old one and a new one).
  Each is its own row, with its own dates. To find all of a facility's data for a data
  type, search EVERY AA listed for that facility and data type.
- No row for a data type means no AA is expected to carry it (for example a hospital
  whose CCDs are not sent).
- Shared (system) AAs such as NYCHH, NYPRES, NYUMC, CHSLI and MSMC appear on many
  facilities. Their data can't be split by hospital.
- Hixny files CCDs under <AA>DOC; the file already lists that DOC AA as the CCD row.
- end_date on an old AA is the last document date seen under it (date taken from the
  S3 key), as of the 2026-11-23 inventory snapshot.
- Match AAs case-insensitively: upper(x.aa) = upper(l.assigning_authority).

To update: replace the one file in S3 (overwrite the same key). The bucket has no
versioning, so first keep a dated copy OUTSIDE this folder
(s3://pdr-nyec-local/Lookup-AABydataType-BACKUPS/). Never leave two files here.

Examples:
  -- every AA ever used for CCDs, by facility
  SELECT nys_facility_id, hospital_name,
         array_join(array_agg(assigning_authority ORDER BY assigning_authority), ', ') AS ccd_aas
  FROM pdr_inventory.lookup_aa_by_data_type
  WHERE data_type = 'CCD'
  GROUP BY 1, 2;

  -- AAs valid on a given date
  SELECT * FROM pdr_inventory.lookup_aa_by_data_type
  WHERE data_type = 'CCD'
    AND (nullif(start_date, '') IS NULL OR date '2026-07-01' >= date(start_date))
    AND (nullif(end_date,   '') IS NULL OR date '2026-07-01' <= date(end_date));
*/

CREATE EXTERNAL TABLE pdr_inventory.lookup_aa_by_data_type (
  qe string,
  hospital_name string,
  nys_facility_id string,
  data_type string,
  assigning_authority string,
  start_date string,
  end_date string
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
  'separatorChar' = ',',
  'quoteChar' = '"',
  'escapeChar' = '\\'
)
STORED AS TEXTFILE
LOCATION 's3://pdr-nyec-local/Lookup-AABydataType/'
TBLPROPERTIES ('skip.header.line.count' = '1');
