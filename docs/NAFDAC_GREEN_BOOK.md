# NAFDAC Green Book — using Nigerian registration data for brand coverage

## What it is
The **NAFDAC Greenbook** is NAFDAC's registered-drug database, linked from
nafdac.gov.ng as “NAFDAC Greenbook (Registered Drug Database)” →
<https://greenbook.nafdac.gov.ng>. (NAFDAC also publishes a registered-products
table at <https://nafdac.gov.ng/productstable/>.) It lists products registered in
Nigeria with their brand/product name, generic/active ingredient, marketing
authorisation holder and registration details.

## What it can and cannot do for PregSafe
- ✅ **Brand streamlining:** map the brands Nigerians actually buy (Panadol,
  Emzor/Fidson generics, Coartem, septrin…) to the generic PregSafe already
  curates, so search, voice and scan match on first try.
- ❌ **No pregnancy-safety data:** the Green Book contains no FDA/PLLR categories,
  trimester rules or interaction data. A brand row must never create or change a
  safety answer. Generics found in the Green Book but absent from
  `data/drugs.json` become **coverage gaps** for pharmacist curation from the
  current label/WHO/national guidance — with the source recorded.

## Access reality (checked 21 Dec 2026)
No public bulk API/download was found; the Green Book is a searchable web
database (the fetch tool timed out on it during v12 research, and nafdac.gov.ng
links to it as a database UI rather than a dataset). So the $0 workflow is
manual export → importer → pharmacist verification:

1. Search each generic in `data/drugs.json` (49) plus the gap list
   (metronidazole/Flagyl, sulfadoxine-pyrimethamine/Fansidar for IPTp,
   co-trimoxazole/Septrin, diclofenac/Voltaren, metformin/Glucophage,
   amlodipine/Norvasc, nifedipine/Adalat) at greenbook.nafdac.gov.ng.
2. Save/export rows as CSV with columns resembling
   `product_name, generic_name, holder, registration_no`
   (Excel “Save As CSV” works if you get a spreadsheet; typing screenshot rows
   into a CSV is equally valid — the importer is column-flexible).
3. Run: `py tools/import_nafdac.py --input <export.csv>`
   - merges new rows into `data/nigerian_brands.csv` (deduped, status
     `seed_unverified` unless you pass `--status pharmacist_verified` **after** review),
   - regenerates `prototype/brands.js` (aliases only for generics already in the DB),
   - prints the coverage-gap list.
4. Pharmacist verifies each imported row in the CSV (brand↔generic, holder,
   reg. no.), flips status, commits `data/nigerian_brands.csv` + `prototype/brands.js`.
5. Check coverage anytime in the professional dashboard → NAFDAC tab.

## Current seed (v12)
`data/nigerian_brands.csv` ships with ~68 rows: brands already in
`prototype/data.js` (`known_from_prototype_db`), plausible Nigerian-market seeds
(`seed_unverified`: Lumartem, Artefan, Brufen, Omez, Emzor/Fidson-prefixed
generics…), and 7 deliberate gap rows. **Seed rows are unverified** — they exist
to be confirmed against the Green Book, not as regulatory fact. Brand names are
trademarks of their owners; PregSafe uses them nominatively for identification only.

## Beyond brands (future, still pharmacist-gated)
- Scan-tab integration: barcode/NAFDAC reg. no. → Green Book product → generic →
  existing checker (needs a barcode→registration mapping the demo does not yet have).
- Gap generics (Fansidar/SP, metronidazole, diclofenac…) curated with current
  WHO/national pregnancy guidance — the single biggest Nigerian-relevance upgrade
  to the lookup, ahead of any ML tuning.
