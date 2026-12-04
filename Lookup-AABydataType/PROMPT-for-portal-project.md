# Prompt for the other project (Portal40-SideBySideV0)

Paste the text in the box to the other Kiro. Attach `HANDOFF-for-other-project.md` from this folder, or tell it to read that file in the SQLForS3InventoryOfPDR repo.

> I need two changes in this project. Read `Lookup-AABydataType/HANDOFF-for-other-project.md` first. It describes the new layout of the AA lookup.
>
> **Change 1: use the new lookup.**
> The lookup `pdr_inventory.lookup_aa_by_data_type` (S3: `s3://pdr-nyec-local/Lookup-AABydataType/UnifiedHospitalAALookup.csv`) is now one row per qe / facility / data type / assigning authority, with columns `qe, hospital_name, nys_facility_id, data_type, assigning_authority, start_date, end_date`. The old columns `ccd_aa, trn_aa, lab_aa, adt_aa, aa_status, legacy_cutover_date` no longer exist. A facility can have several AAs for one data type.
> 1. Replace `lookups/UnifiedHospitalAALookup.csv` and the code that reads it (`build_reports.py`, `load_unified_lookup`, the AA Mappings page) with a read from the Athena table or the S3 file. Don't keep a local copy.
> 2. Use rows with no `end_date` as the current AAs. Rows with an `end_date` are old AAs; search them too when you look for history.
> 3. Don't edit the S3 file or the Athena table. If the lookup needs a change, tell me.
>
> **Change 2: fix the Hospital Volume report. The Healthix CCD count ("17 of 74") is wrong.**
> Cause: `SQLExamples/reportonhospitals.sql` builds its `hospitals` CTE from the Salesforce table `lookup_hospital_assigning_authorities` and LEFT JOINs the PDR counts on that Salesforce code. Any AA that isn't a Salesforce hospital code never appears in the output JSON. `build_reports.py` then looks up (qe, CCD AA) and gets 0. `NYCHH`, `NYPRES`, `NYUMC` and `CHSLI` (31 Healthix hospitals) are lost this way. The existing warning "AAs in the unified lookup had no Athena data" lists them.
> 1. Change the SQL to return counts for every (qe, assigning_authority, data type) present in PDR, with no Salesforce join. Let `build_reports.py` match those counts to the lookup.
> 2. Group by (qe, aa), not aa alone. QE is the bucket name without `nyec-pdr-prod-` and `-part2`. Today `MMC` has identical CCD, TRN and LAB counts under Bronx RHIO and Healthix, and `WCCHS` under HEALTHeLINK and Rochester RHIO.
> 3. For a hospital on a shared AA (more than one facility lists that AA for the data type), show the AA's total labelled "shared AA, system total". Never add a shared AA's counts across hospitals, and don't present it as proof that each hospital is sending.
> 4. Make `build_reports.py` fail with a clear error, not a warning, when a lookup AA has no counts for its QE.
> 5. Count only real-time documents (exclude `backload/`, `processed/` and `error/`), dated by the submission date in the S3 key, not `last_modified_date`.
> 6. Only evaluate the AAs the lookup lists for each data type. Don't search other AAs.
>
> **How to check your work (Healthix, CCDs, a recent 7-day window, any inventory snapshot from the last few days):**
> - The lookup has 103 distinct Healthix `nys_facility_id` values. Salesforce also has 103 Healthix hospital IDs of type "Article 28 - Hospital".
> - About 96 of those 103 (93%) should show CCDs in the last 7 days. The ones that don't: Calvary (2 IDs), John T. Mather, Mount Sinai Beth Israel, Rockefeller University Hospital, NYU Langone Tisch (ID 9753) and South Nassau off-campus ED (ID 9691). Small differences from the window you pick are fine. Tell me about large ones.
> - About 70 of the 103 are on shared AAs. About 26 are on their own AA.
> - Real-time CCDs for the system AAs over about Nov 4 to Nov 13, 2026: `NYCHH` ~196K, `NYPRES` ~516K, `NYUMC` ~769K, `CHSLI` ~41K. Your snapshot may be older, so expect your counts to be up to about 10% lower.
>
> When finished, list every file you changed and anything you couldn't convert.
