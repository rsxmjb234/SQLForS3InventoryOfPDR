# Healthix CCDs right now

**Inventory snapshot:** `2026-11-27-01-00` (3 days before 2026-11-30). **Data through:** 2026-11-26. **"Right now" window:** 2026-11-20 to 2026-11-26 (7 days).

## Answer

Of the **103** distinct HIFSS IDs that Salesforce lists for Healthix hospitals (each counted once), **96 (93%)** show evidence of CCDs in the last 7 days. **7 (7%)** do not.

| Status | HIFSS IDs | % of 103 |
|---|---|---|
| A. Sending on its own AA | 26 | 25% |
| B. Sending via a shared AA (system total, not provable per hospital) | 70 | 68% |
| D. CCD AA listed, no CCDs in the last 7 days | 7 | 7% |

**Solid evidence:** 94 of 103 (91%). 2 more are counted above on weak evidence (one day and under 100 CCDs): HUNTINGTON HOSPITAL (913); South Shore University Hospital (924).

**How strong the evidence is.** Only status A can be shown hospital by hospital, because that AA belongs to one hospital. In B, the CCDs arrive under an AA that several hospitals share (a health system AA such as NYCHH or MSMC), and PDR cannot tell which hospital produced a document. The AA is active, but one hospital could be sending nothing and the total would look the same.

**Unmapped CCD sources:** 547 Healthix AAs sent CCDs in the window but are not in the AA lookup at all (44.3% of all Healthix real-time CCDs). The largest: NPP (348,338), NSLIJHS (219,846), ACPNY (46,062), SSUH (25,121), IFH (23,367), NYF (20,468).

## Hospital lists by status

### A. Sending on its own AA (26)

| Hospital | HIFSS ID | AA(s) examined | CCDs 7d | CCDs 3d | Days with CCDs (of 7) | Notes |
|---|---|---|---|---|---|---|
| HENRY J. CARTER SPECIALTY HOSPITAL | 1486 | CARTER | 60 | 25 | 7 |  |
| UNIVERSITY HOSPITAL OF BROOKLYN | 1320 | DMC | 268 | 122 | 7 |  |
| FLUSHING HOSPITAL MEDICAL CENTER | 1628 | FHMC | 1,942 | 1,025 | 7 |  |
| Glen Head STARS Program of Glen Cove Hospital | 15848 | GC, GCV (shared by 2) | 9,364 | 9,364 | 3 |  |
| HOSPITAL FOR SPECIAL SURGERY | 1447 | HSS | 30,604 | 25,628 | 4 |  |
| HUNTINGTON HOSPITAL | 913 | HUNT | 54 | 54 | 1 | WEAK EVIDENCE: only 54 CCDs on 1 day |
| JAMAICA HOSPITAL MEDICAL CENTER | 1629 | JHMC | 15,432 | 7,269 | 7 |  |
| Northwell Greenwich Village Hospital | 9700 | LHGV | 7,612 | 7,612 | 3 |  |
| LENOX HILL HOSPITAL | 1450 | LHH | 25,345 | 25,345 | 3 |  |
| LONG ISLAND JEWISH FOREST HILLS | 1638 | LIJFH | 14,596 | 14,596 | 3 |  |
| LONG ISLAND JEWISH VALLEY STREAM | 518 | LIJVS | 12,456 | 12,455 | 4 |  |
| MAIMONIDES MEDICAL CENTER | 1305 | MMC | 2,674 | 976 | 7 |  |
| NASSAU UNIVERSITY MEDICAL CENTER | 528 | NUMC | 4,498 | 2,256 | 7 |  |
| NORTHERN WESTCHESTER HOSPITAL | 1117 | NWH | 11,431 | 11,431 | 3 |  |
| Maimonides Midwood Community Hospital | 1293 | NYCH | 498 | 199 | 7 |  |
| PECONIC BAY MEDICAL CENTER | 938 | PBC | 11,220 | 11,220 | 3 |  |
| Phelps Hospital | 1129 | PH | 13,570 | 13,570 | 3 |  |
| PLAINVIEW HOSPITAL | 552 | PLVH | 9,811 | 9,811 | 3 |  |
| RICHMOND UNIVERSITY MEDICAL CENTER | 1738 | RUMC | 2,640 | 1,031 | 7 |  |
| STATEN ISLAND UNIVERSITY HOSP-NORTH | 1740 | SIUHN | 45,445 | 45,445 | 3 |  |
| Staten Island University Hospital Prince's Bay | 1737 | SIUPB | 9,438 | 9,438 | 3 |  |
| ST JOHNS EPISCOPAL HOSPITAL SO SHORE | 1635 | SJEH | 3,585 | 1,476 | 7 |  |
| Stony Brook Southampton Hospital | 889 | SOUTHAMPTON | 2,074 | 956 | 7 |  |
| South Shore University Hospital | 924 | SSH | 58 | 58 | 1 | WEAK EVIDENCE: only 58 CCDs on 1 day |
| SYOSSET HOSPITAL | 550 | SY | 3,551 | 3,551 | 3 |  |
| BROOKLYN HOSPITAL CENTER - DOWNTOWN CAMPUS | 1288 | TBHC | 15,370 | 6,397 | 7 |  |

### B. Sending via a shared AA (system total, not provable per hospital) (70)

| Hospital | HIFSS ID | AA(s) examined | CCDs 7d | CCDs 3d | Days with CCDs (of 7) | Notes |
|---|---|---|---|---|---|---|
| Good Samaritan University Hospital | 925 | CHSLI (shared by 6) | 22,066 | 10,540 | 7 |  |
| Good Samaritan University Hospital St. Charles Campus | 896 | CHSLI (shared by 6) | 22,066 | 10,540 | 7 |  |
| Mercy Hospital | 513 | CHSLI (shared by 6) | 22,066 | 10,540 | 7 |  |
| ST CATHERINE OF SIENA HOSPITAL | 943 | CHSLI (shared by 6) | 22,066 | 10,540 | 7 |  |
| St. Francis Hospital & Heart Center | 563 | CHSLI (shared by 6) | 22,066 | 10,540 | 7 |  |
| ST. JOSEPH HOSPITAL | 551 | CHSLI (shared by 6) | 22,066 | 10,540 | 7 |  |
| GLEN COVE HOSPITAL | 490 | GC (shared by 2) | 9,363 | 9,363 | 3 |  |
| Center for Advanced Medicine | 6856 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| Early Childhood Intervention Program | 4211 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| Greenlawn Cancer Center | 15319 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| Irving Goldman Family Care Center | 3465 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| Long Island Jewish Medical Center Primary Care Extension Clinic | 10263 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| Manhasset Ambulatory Care Center | 4415 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| North Shore LIJ Imaging at Garden City | 9725 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| North Shore LIJ Imaging at Great South Bay | 9172 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| Northwell Health Multispecialty and Imaging Services at Glen Cove | 9377 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| NSUH Imaging at Great Neck | 9251 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| NSUH LIJ Imaging at Syosset | 9428 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| NSUH Sleep Studies Center | 7091 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| Pediatric & Adolescent Med Clinic | 6281 | LIJ, LIJMC (shared by 14) | 57,684 | 57,684 | 3 |  |
| LONG ISLAND JEWISH MEDICAL CENTER | 1630 | LIJMC (shared by 14) | 57,681 | 57,681 | 3 |  |
| David H. Koch Center For Cancer Care | 10355 | MSKCC (shared by 2) | 24,069 | 11,511 | 7 |  |
| MEMORIAL HOSPITAL FOR CANCER AND ALLIED DISEASES | 1453 | MSKCC (shared by 2) | 24,069 | 11,511 | 7 |  |
| Mount Sinai -  Behavioral Health Center | 15437 | MSMC (shared by 8) | 77,325 | 35,644 | 7 |  |
| MOUNT SINAI BROOKLYN | 1324 | MSMC (shared by 8) | 77,325 | 35,644 | 7 | old CCD AA(s) retired: BIKH |
| MOUNT SINAI HOSPITAL | 1456 | MSMC (shared by 8) | 77,325 | 35,644 | 7 |  |
| MOUNT SINAI HOSPITAL - MOUNT SINAI HOSPITAL OF QUEENS | 1639 | MSMC (shared by 8) | 77,325 | 35,644 | 7 | old CCD AA(s) retired: MSHQ |
| Mount Sinai Morningside | 1469 | MSMC (shared by 8) | 77,325 | 35,644 | 7 | old CCD AA(s) retired: STLH |
| Mount Sinai South Nassau | 527 | MSMC (shared by 8) | 77,325 | 35,644 | 7 | old CCD AA(s) retired: MSSN |
| MOUNT SINAI WEST | 1466 | MSMC (shared by 8) | 77,325 | 35,644 | 7 | old CCD AA(s) retired: RVTH |
| NEW YORK EYE AND EAR INFIRMARY OF MOUNT SINAI | 1460 | MSMC (shared by 8) | 77,325 | 35,644 | 7 | old CCD AA(s) retired: MSNYEE |
| NORTH SHORE UNIVERSITY HOSPITAL | 541 | NHSUH (shared by 4) | 65,968 | 65,968 | 3 |  |
| NSUH Comprehensive Wound Care Center and Vascular Access Program | 9112 | NHSUH, NSUH (shared by 4) | 65,970 | 65,970 | 3 |  |
| NSUH Imaging at Huntington | 9821 | NHSUH, NSUH (shared by 4) | 65,970 | 65,970 | 3 |  |
| The NSUH Imaging Center at Smithtown | 9960 | NHSUH, NSUH (shared by 4) | 65,970 | 65,970 | 3 |  |
| BELLEVUE HOSPITAL CENTER | 1438 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| ELMHURST HOSPITAL CENTER | 1626 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| HARLEM HOSPITAL CENTER | 1445 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| JACOBI MEDICAL CENTER | 1165 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| KINGS COUNTY HOSPITAL CENTER | 1301 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| LINCOLN MEDICAL & MENTAL HEALTH CENTER | 1172 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| METROPOLITAN HOSPITAL CENTER | 1454 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| NORTH CENTRAL BRONX HOSPITAL | 1186 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| QUEENS HOSPITAL CENTER | 1633 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| South Brooklyn Health | 1294 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| WOODHULL MEDICAL & MENTAL HEALTH CENTER | 1692 | NYCHH (shared by 11) | 128,719 | 50,783 | 7 |  |
| NEW YORK PRESBYTERIAN HOSPITAL - ALLEN HOSPITAL | 3975 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| NEW YORK PRESBYTERIAN HOSPITAL - COLUMBIA PRESBYTERIAN CENTER | 1464 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| NEW YORK PRESBYTERIAN HOSPITAL - NEW YORK WEILL CORNELL CENTER | 1458 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| New York-Presbyterian David H. Koch Center | 10139 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| New York-Presbyterian Westchester | 1122 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| New York-Presbyterian Westchester Behavioral Health Center | 1047 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| NEW YORK-PRESBYTERIAN/LOWER MANHATTAN HOSPITAL | 1437 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| NewYork-Presbyterian Brooklyn Methodist Hospital | 1306 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| NEWYORK-PRESBYTERIAN/QUEENS | 1637 | NYPRES (shared by 9) | 292,941 | 136,839 | 7 |  |
| NYU Langone Hospital - Suffolk | 885 | NYUMC (shared by 5) | 425,423 | 204,355 | 7 |  |
| NYU Langone Hospital-Brooklyn | 1304 | NYUMC (shared by 5) | 425,423 | 204,355 | 7 |  |
| NYU Langone Hospital-Long Island | 511 | NYUMC (shared by 5) | 425,423 | 204,355 | 7 |  |
| NYU Langone Hospitals | 1463 | NYUMC (shared by 5) | 425,423 | 204,355 | 7 |  |
| NYU Langone Orthopedic Hospital | 1446 | NYUMC (shared by 5) | 425,423 | 204,355 | 7 |  |
| BROOKDALE HOSPITAL MEDICAL CENTER | 1286 | OBHS (shared by 3) | 12,242 | 5,528 | 7 |  |
| INTERFAITH MEDICAL CENTER | 1309 | OBHS (shared by 3) | 12,242 | 5,528 | 7 |  |
| Kingsbrook Jewish Medical Village | 1315 | OBHS (shared by 3) | 12,242 | 5,528 | 7 |  |
| Stony Brook Eastern Long Island Hospital | 891 | STONYBROOK (shared by 2) | 22,418 | 12,335 | 7 |  |
| Stony Brook University Hospital | 245 | STONYBROOK (shared by 2) | 22,418 | 12,335 | 7 |  |
| Women's Health Center Ext Clinic | 6581 | WHMC (shared by 5) | 6,095 | 2,945 | 7 |  |
| Wyckoff Doctors at Myrtle | 10130 | WHMC (shared by 5) | 6,095 | 2,945 | 7 |  |
| WYCKOFF HEIGHTS MEDICAL CENTER | 1318 | WHMC (shared by 5) | 6,095 | 2,945 | 7 |  |
| Wyckoff Heights Medical Center Extension Clinic | 9067 | WHMC (shared by 5) | 6,095 | 2,945 | 7 |  |
| Wyckoff Heights Medical Center Pediatric Center | 9512 | WHMC (shared by 5) | 6,095 | 2,945 | 7 |  |

### D. CCD AA listed, no CCDs in the last 7 days (7)

| Hospital | HIFSS ID | AA(s) examined | CCDs 7d | CCDs 3d | Days with CCDs (of 7) | Notes |
|---|---|---|---|---|---|---|
| MOUNT SINAI BETH ISRAEL | 1439 | BIPD | 0 | 0 | 0 | no real-time CCD in the last 60 days |
| Calvary Hospital | 10223 | CAL (shared by 2) | 0 | 0 | 0 | no real-time CCD in the last 60 days |
| Calvary Hospital Inc | 1175 | CAL (shared by 2) | 0 | 0 | 0 | no real-time CCD in the last 60 days |
| JOHN T MATHER MEMORIAL HOSPITAL OF PORT JEFFERSON NEW YORK INC | 895 | MATH | 0 | 0 | 0 | last real-time CCD 2026-11-06 |
| SOUTH NASSAU COMMUNITIES HOSPITAL OFF-CAMPUS EMERGENCY DEPARTMENT | 9691 | MSSN, SNCH | 0 | 0 | 0 | no real-time CCD in the last 60 days |
| NYU Langone Hospital - Joseph S. and Diane H. Steinberg Ambulatory Care Center | 9753 | NYUTISCH | 0 | 0 | 0 | no real-time CCD in the last 60 days |
| ROCKEFELLER UNIVERSITY HOSPITAL | 1465 | RUH | 0 | 0 | 0 | no real-time CCD in the last 60 days |

## Result by where the hospital's AAs came from

| Source of AA list | HIFSS IDs | Sending | % sending |
|---|---|---|---|
| Healthix mapping | 75 | 72 | 96% |
| Added from Salesforce | 28 | 24 | 86% |

"Healthix mapping" hospitals have the CCD AA Healthix gave us. "Added from Salesforce" are IDs that Salesforce lists for Healthix but Healthix's mapping does not include (mostly Northwell and Wyckoff extension clinics). For those, the only AA known is the Salesforce code, so it is used as the ADT AA and the CCD AA. Many of them share one code (for example LIJMC), so their result is the same shared-AA total, not proof for each clinic.

## How this was calculated

1. **The list of hospitals.** Every distinct HIFSS (NYS facility) ID in the Salesforce AA table (`lookup_hospital_assigning_authorities`) with QE Healthix, organization type "Article 28 - Hospital" and record type "Assigning Authority". An ID that appears on several rows counts once. That is 103 IDs, and it is the denominator.
2. **Which AA to look at.** Only the AAs the shared lookup `pdr_inventory.lookup_aa_by_data_type` lists for CCDs (`data_type = CCD`, no `end_date`). Retired AAs are ignored for "right now". Where no CCD AA was known, the CCD AA was set to the ADT AA. On 2026-11-30 that added 22 CCD rows for hospitals in Healthix's mapping (Northwell, HSS, Calvary) and 96 rows (ADT and CCD) for the 28 IDs that only Salesforce lists, using their Salesforce AA code.
3. **What counts as a CCD.** An object in the Healthix buckets whose S3 path has a `ccd` segment, from the latest inventory version with no delete marker. Paths starting with `processed/` or `error/` are excluded. Objects under `backload/` are excluded, so only real-time submissions count.
4. **Which day a CCD belongs to.** The submission date in the S3 path (`<AA>/ccd/YYYY/Mon/DD/...`), not the file's last-modified time, which S3 rewrites reset.
5. **Evidence rule.** A hospital is "sending" if at least one of its listed CCD AAs has one or more real-time CCDs dated in the 7-day window. No other AA is searched.
6. **Shared AAs.** An AA is shared if it is the current CCD AA for more than one HIFSS ID. Its volume is a system total and is never added across hospitals.
7. **Snapshot check.** The snapshot holds 287,961,986 Healthix objects against 287,226,786 the day before (ratio 1.003), so it is complete.

## Limits

- The snapshot lags real time, so anything sent after 2026-11-26 is not counted.
- "Sending" means at least one CCD in 7 days. It says nothing about whether the volume is normal. Small hospitals can have quiet days.
- Salesforce and the AA lookup are only as current as their last update. Sources not in the lookup (the unmapped list in `ccd-aa-activity.csv`) can't be matched to a hospital.
- Northwell sources `NPP` and `NSLIJHS` are system-level AAs. They can't be matched to a hospital.

Files in this folder: `hospital-status.csv` (one row per HIFSS ID), `ccd-aa-activity.csv` (one row per AA), `daily-ccd-by-aa.csv` (raw daily counts for the last 60 days), `build_report.py` (rerun it to refresh).
