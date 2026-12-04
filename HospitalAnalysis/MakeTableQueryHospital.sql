/*
Salesforce (SFDC) hospital AA roster, with the SPARCS size added.
File: s3://pdr-nyec-local/Lookup-Hospital assigning Authorities/AA Code Report_with_SCALER_SIZE.csv
      (keep exactly ONE file in that folder; built by 4-Scripts/FixSFDCExport.py)

Columns are read by POSITION. Never insert a column in the middle; add new ones at the end.

2026-12-04: Salesforce added five columns. They come after scaler_size:
  denominator                 1 or 0 from Salesforce (Denominator)
  created_date                YYYY-MM-DD HH:MM:SS (Created Date)
  created_by_full_name        (Created By: Full Name)
  last_modified_date          YYYY-MM-DD HH:MM:SS (Last Modified Date)
  last_modified_by_full_name  (Last Modified By: Full Name)
The live table was updated in place with:
  ALTER TABLE pdr_inventory.lookup_hospital_assigning_authorities ADD COLUMNS (
    denominator string, created_date string, created_by_full_name string,
    last_modified_date string, last_modified_by_full_name string);
Use the CREATE below only to rebuild the table from scratch.
Salesforce also renamed three columns in its export (NYS/Facility ID, Record Link, QE: QE Name);
the script maps them back, so the column names here did not change.
*/
DROP TABLE IF EXISTS lookup_hospital_assigning_authorities;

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
  scaler_size string,
  denominator string,
  created_date string,
  created_by_full_name string,
  last_modified_date string,
  last_modified_by_full_name string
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
