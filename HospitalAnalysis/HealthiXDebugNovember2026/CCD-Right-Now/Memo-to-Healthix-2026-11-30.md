# Memo: Healthix CCDs in the PDR

**To:** Healthix team
**From:** Michael Berger, NYeC
**Date:** November 30, 2026
**Subject:** Great progress on CCDs, and what we still can't see

## Summary

Thank you. The mapping you sent on 11/23 and the fixes since then made a real difference. Of the 103 Healthix hospital HIFSS IDs in Salesforce, **96 (93%) show CCDs arriving in the PDR in the last 7 days**. A week ago we could not confirm that for 26 hospitals. Seven IDs remain, and we have questions about them below.

This is based on the PDR inventory snapshot of Nov 27, which covers data through Nov 26.

## Progress

- **Northwell is sending.** Starting Nov 24, CCDs arrive on the individual hospital codes for Glen Cove, Lenox Hill, LIJ Medical Center, LIJ Forest Hills, LIJ Valley Stream, North Shore University, Northern Westchester, Peconic Bay, Phelps, Plainview, SIUH North, SIUH Prince's Bay and Syosset. That is about 290,000 CCDs across those 13 codes in three days. `NPP` and `NSLIJHS` also began sending on Nov 24, about 570,000 CCDs between them.
- **HSS is fixed.** CCDs now arrive on `HSS` (about 30,600 from Nov 20 to Nov 26, on 4 of those 7 days). We saw none before.
- **Your mapping resolved our open questions.** The Mount Sinai hospitals send CCDs under `MSMC`, and the NYC H+H, NewYork-Presbyterian, NYU Langone and Catholic Health hospitals send under their system codes (`NYCHH`, `NYPRES`, `NYUMC`, `CHSLI`). All of these are active every day.
- **Hospitals sending on their own code are steady.** Eleven hospitals (for example Jamaica, Brooklyn Hospital Center, Wyckoff, Flushing and Nassau University) sent CCDs on each of the last 7 days.

## What we see

| | HIFSS IDs |
|---|---|
| Sending on its own hospital code | 26 |
| Sending under a shared system code | 70 |
| Not sending in the last 7 days | 7 |
| **Total** | **103** |

Of the 75 hospitals in your mapping, 72 (96%) are sending. Of the 28 more that Salesforce lists for Healthix, 24 are.

## What we don't see

1. **John T. Mather (`MATH`).** CCDs arrived steadily until Nov 6 and none since. What changed?
2. **Calvary (`CAL`, two HIFSS IDs).** No CCDs in the last 60 days. Your mapping shows ADT only. Does Calvary send CCDs, and on which code?
3. **Huntington and South Shore.** We see only about 55 CCDs each, all on Nov 24. Is their CCD feed fully live?
4. **Four hospitals Salesforce lists under Healthix that are not in your mapping and show no CCDs:** Mount Sinai Beth Israel, Rockefeller University Hospital, NYU Langone Tisch (ID 9753) and South Nassau off-campus ED (ID 9691). Are they in scope, and on which code?
5. **Which hospital sent a CCD under a system code.** For the 70 hospitals on shared codes, we can confirm the system code is active but not that each hospital is sending, because the document path carries only the system code. A monthly count of CCDs per HIFSS ID would close this gap.
6. **What `NPP` and `NSLIJHS` cover.** They are not in our hospital list, so we can't tie them to a hospital.
7. **Mount Sinai codes.** The individual satellite codes (`BIKH`, `MSHQ`, `RVTH`, `STLH`, `MSSN`, `MSNYEE`) carried CCDs until early August, and everything now arrives on `MSMC`. Was that consolidation intended, and are the old codes retired? The same question applies to the NYC H+H, NewYork-Presbyterian, NYU Langone and Catholic Health hospital codes, which hold only an earlier historical load (March to July).

## How we measured

A hospital counts as sending if at least one CCD was submitted in the 7 days of Nov 20 to Nov 26 under a code you listed for CCDs. We use the submission date in the document path, and we exclude backload. Where no CCD code was known, we used the hospital's ADT code. The snapshot lags real time by about a day, so anything sent after Nov 26 is not counted.

Thank you again for the quick work.
