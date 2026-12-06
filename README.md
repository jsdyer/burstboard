# Burst Board

Search individual fast radio bursts and compare the repeating sources identified in the [second CHIME/FRB catalogue](https://chime-frb.ca/catalogs/catalog2). Query names, associations and UTC date ranges in the browser. Each detection links to the collaboration’s record, plots and data products.

<!-- coolcode:guide -->
Start with two flashes just 15 milliseconds apart. Drag the slider to move through the recorded arrivals from the same source, or compare its shortest and longest gaps. CHIME can miss flashes while that part of the sky is out of view. Switch to the day with 11 detections or see how one burst splits into five parts at different radio frequencies. Open a burst name for the original telescope plots.
<!-- /coolcode:guide -->

## Reading a detection

The opening examples come from the current release. For the source with the most timed detections, the first link opens its closest pair. The second link finds the largest number of timed detections from one source on a single UTC day. The third uses the first worked spectrum in the configuration. Recheck the examples in this guide after a new release.

Try [two arrivals 15 milliseconds apart](https://coolcode.ca/burstboard/?source=FRB20220912A&pair=FRB20221116F#compare) or [11 arrivals on December 3, 2022](https://coolcode.ca/burstboard/?source=FRB20220912A&from=2022-12-03&through=2022-12-03#compare). Tick spacing represents elapsed time. The slider advances by one pair, including close arrivals that overlap on screen. The endpoints are consecutive *matching* timed bursts in one source association. A name filter can omit intervening events. Times use the millisecond precision retained in this capture. Opening “Link to this view” includes the applied source, query, dates and first burst of the pair in the URL. Editing filters alone stays local.


The edition released January 14, 2026 contains 5,045 component rows, 4,539 distinct named bursts and 83 repeating sources. CoolCode groups components sharing a burst identity, checks association consistency, and uses the earliest measured component arrival at 400.195 MHz (MJD converted to UTC). A burst lacking a measurement remains searchable by name. The median gap uses consecutive measured detections within one source and the selected date interval. Distinct detections can be separated by observing gaps. Upper/lower transit exposure is retained in hours with the collaboration’s exposure notes, and is never summed across bursts. Missing values and zero exposure are distinct.

Credit the CHIME/FRB Collaboration, its [Catalogue 2 publication](https://arxiv.org/abs/2601.09399) and [catalogue data, DOI 10.11570/25.0066](https://doi.org/10.11570/25.0066). Consult the [collaboration’s data-use and citation guidance](https://chime-frb.ca/about) for your own reuse. CHIME observations are made in British Columbia. Search terms and date selections stay in the browser. External record links open CHIME by published event name.

## Component spectra

The [frequency explorer](https://coolcode.ca/burstboard/spectra/) searches all 5,045 component rows, including the 84 with no fitted frequency bounds in the January 2026 edition. Enter a positive frequency in MHz to keep only bursts with at least one fitted component band containing that value. A search with no frequency includes incompletely measured bursts. You can filter by name, repeating-source association and single- or multi-component events, then open any result to inspect the component rows. Link to this search creates a URL with the applied filters. Typing and filtering use the downloaded capture locally. Opening or sharing the resulting link includes the search terms in its URL.

Low and high are CHIME’s fitted-spectrum bounds at ten percent of the component’s model maximum, clipped at the observing-band edges. Peak is the fitted maximum. The search compares the unrounded bounds inclusively and displays the three frequencies rounded to 0.1 MHz. Missing bounds and peaks are shown individually. These fitted bands describe the portion of the model inside CHIME’s observing band; they do not determine the source’s full emission bandwidth or a population occurrence rate. Component numbers use the zero-based CSV field `sub_num`; CHIME’s public plot tabs are one-based.

The worked spectra for [FRB20181222A](https://coolcode.ca/burstboard/spectra/frb20181222a/) and [FRB20200116B](https://coolcode.ca/burstboard/spectra/frb20200116b/) plot the fitted span and peak for every component and link to the CHIME record. The same official CSV drives the timelines and spectroscopy. The collector checks MHz units, component identifiers and frequency ordering before publication. No additional network source or scheduled check is required.

## Expand or customize

Edit `featured`, `default_source` or `page_size` in `web/config.json`. For example, add another repeating source from the dropdown to `featured` to generate a dated static profile. The explorer includes every catalogue association regardless of featured status. Add an entry such as `{"burst":"FRB20201014B","mhz":600}` to `spectrum_examples` to publish another worked component comparison from the same capture. No API key is needed. Run `python3 scripts/refresh.py` to read the official release metadata and CSV. For offline validation, pass `--metadata manifest.json --csv catalogue.csv`. A local replay never advances the public freshness timestamp.

On the sixth of each month at 07:21 UTC, or on manual dispatch, `.github/workflows/pages.yml` verifies the release and reconciles the number of distinct bursts, components and repeating sources. A successful source check records its actual UTC time in `web/data/status.json`. Retrieval and validation failures preserve the preceding deployment. The separate schedule guard manages inactivity; the publication date shown in the explorer always comes from CHIME.

## Build and publish

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. For the phone and desktop tests, install `tests/browser-requirements.txt` and Playwright Chromium, then run `python3 tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use an existing Chromium binary. Preview with `python3 -m http.server --directory dist 8000`. Push to main for the tested Pages publication. The offline build generates the featured timelines, directory and sitemap. [Published tool](https://coolcode.ca/burstboard/)
