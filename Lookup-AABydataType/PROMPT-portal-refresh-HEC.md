# Prompt for the portal project: HealtheConnections shows zero everywhere

Paste the text in the box to the other Kiro.

> The Hospital Volume report shows 0 for every HealtheConnections hospital (58 rows, all zeros for CCD, TRN, LAB and ADT), while the QE totals show about 4M CCDs. The cause is a stale lookup copy.
>
> **Cause.** `lookups/lookup_aa_by_data_type.csv` is the S3 file as it was before 2026-11-30 midday: 278,430 bytes, md5 `d3241518d0a5a4e38993e402b1fac7b9`. It lists only the OLD numeric AAs for HealtheConnections (53 codes such as `2531` and `1000`). PDR now stores HealtheConnections data under the NEW letter AAs (`GUTHRIE`, `UHS`, `MONTE-WP` and so on, 391 of them in `SQLExamples/reportonhospitals.json`). None of the 53 numeric codes appear in the SQL output, so every join returns 0.
>
> **The S3 lookup was fixed.** `s3://pdr-nyec-local/Lookup-AABydataType/UnifiedHospitalAALookup.csv` (305,403 bytes, md5 `56987c7a323c5f6d331d4a249bf20d54`) now lists, for each of the 58 HealtheConnections facilities, both the old numeric AAs (with an `end_date`) and the new letter AAs, for all four data types. ADT rows also list the AAs used in `lookup_adt_counts`.
>
> Do this:
> 1. Run `python refresh_reports.py` WITHOUT `--skip-lookup` so the lookup is downloaded again from S3. Then run `build_reports.py` and `build_home.py` and redeploy.
> 2. Confirm the downloaded file's md5 matches the one above (or a newer one). Don't edit the file.
> 3. Make `build_reports.py` stop with a clear error, not a warning, when a QE has a lookup but none of that QE's lookup AAs appear in the Athena output. That would have caught this.
> 4. Make `refresh_reports.py` compare the local lookup's md5 to the S3 object's ETag and warn when they differ.
>
> **How to check.**
> - HealtheConnections should show CCDs for about 48 of 58 facilities, TRN for about 45 and LAB for about 47. This estimate comes from the old-to-new code mapping only, so the real figures can be a few higher.
> - ADT should show for most HealtheConnections facilities (the ADT table has 52 of them).
> - Healthix, HEALTHeLINK, Bronx RHIO and Hixny should not change.
> - About half of HealtheConnections CCDs are on letter AAs that are not in the lookup at all (for example `WELLNOW-EXPERITY` and `AMP`). They can't be tied to a hospital and should not be forced into one.
>
> List what you changed when you finish.
