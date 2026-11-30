# Burst Board

Search individual fast radio bursts and compare the repeating sources identified in the [second CHIME/FRB catalogue](https://chime-frb.ca/catalogs/catalog2). Query names, associations and UTC date ranges in the browser. Each detection links to the collaboration’s record, plots and data products.

<!-- coolcode:guide -->
The initial search opens the 113 distinct bursts associated with FRB20180916B in the January 2026 release. Choose another repeating source to compare measured intervals, or choose Show all bursts and search for an individual name such as FRB20181222A.
<!-- /coolcode:guide -->

## Reading a detection

The edition released January 14, 2026 contains 5,045 component rows, 4,539 distinct named bursts and 83 repeating sources. CoolCode groups components sharing a burst identity, checks association consistency, and uses the earliest measured component arrival at 400.195 MHz (MJD converted to UTC). A burst lacking a measurement remains searchable by name. The median gap uses consecutive measured detections within one source and the selected date interval. Distinct detections can be separated by observing gaps. Upper/lower transit exposure is retained in hours with the collaboration’s exposure notes, and is never summed across bursts. Missing values and zero exposure are distinct.

Credit the CHIME/FRB Collaboration, its [Catalogue 2 publication](https://arxiv.org/abs/2601.09399) and [catalogue data, DOI 10.11570/25.0066](https://doi.org/10.11570/25.0066). Consult the [collaboration’s data-use and citation guidance](https://chime-frb.ca/about) for your own reuse. CHIME observations are made in British Columbia. Search terms and date selections stay in the browser. External record links open CHIME by published event name.

## Expand or customize

Edit `featured`, `default_source` or `page_size` in `web/config.json`. For example, add another repeating source from the dropdown to `featured` to generate a dated static profile. The explorer includes every catalogue association regardless of featured status. No API key is needed. Run `python3 scripts/refresh.py` to read the official release metadata and CSV. For offline validation, pass `--metadata manifest.json --csv catalogue.csv`. A local replay never advances the public freshness timestamp.

On the sixth of each month at 07:21 UTC, or on manual dispatch, `.github/workflows/pages.yml` verifies the release and reconciles the number of distinct bursts, components and repeating sources. A successful source check records its actual UTC time in `web/data/status.json`. Retrieval and validation failures preserve the preceding deployment. The separate schedule guard manages inactivity; the publication date shown in the explorer always comes from CHIME.

## Build and publish

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. For the phone and desktop tests, install `tests/browser-requirements.txt` and Playwright Chromium, then run `python3 tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use an existing Chromium binary. Preview with `python3 -m http.server --directory dist 8000`. Push to main for the tested Pages publication. The offline build generates the featured timelines, directory and sitemap. [Published tool](https://coolcode.ca/burstboard/)
