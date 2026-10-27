
# OnEarth CI Test Scripts

This directory contains files and scripts to test various aspects of OnEarth. The included tests are:

* `test_colormap2vrt.py` -- tests `colormap2vrt.py`
* `test_colormap_html_sld.py` -- tests scripts for converting colormaps to HTML and SLD
* `test_convert_mrf.py` -- tests MRF conversion tool (`convert_mrf.py`)
* `test_gc_service.py` -- tests the OnEarth GetCapabilities Service
* `test_generate_empty_tile.py` -- tests empty tile generation with `oe_generate_empty_tile.py`
* `test_legends.py` -- tests the oe_generate_legend tool with GIBS colormaps
* `test_mapserver.py` -- tests wms requests via mapserver  
* `test_mod_mrf.py` -- tests the mod_mrf module
* `test_mod_reproject.py` -- tests the mod_reproject module
* `test_mod_twms.py` -- tests the mod_twms module
* `test_mod_wmts_wrapper.py` -- tests the mod_wmts_wrapper module
* `test_mrfgen.py` -- tests mrfgen
* `test_periods.py` -- tests `periods.py`
* `test_oe_best_redis.py` -- tests `oe_best_redis.py`
* `test_rgb_to_pal.py` -- tests RGB PNG to palette PNG
* `test_sync_s3.py` -- tests `oe_sync_s3_configs.py` and `oe_sync_s3_idx.py`
* `test_time_service.py` -- tests the OnEarth Time Service
* `test_time_utils.py` -- tests time configuration utilities
* `test_twmsbox_wmts_convert.py` -- tests ancillary WMTS/TWMS helper scripts (`twmsbox2wmts.py` and `wmts2twmsbox.py`)
* `test_validate_palette.py` -- tests `oe_validate_palette.py`
* `test_vectorgen.py` -- tests vectorgen
* `test_image_compare.py` -- tests `image_compare.py`

## Running tests in Docker

There is a script called [run_test_in_docker.sh](../../ci/run_test_in_docker.sh) that will run a test script
inside of a Docker container.  It takes two parameters, the name of the onearth
Docker image to run the test in, and the name of the test script.  After
running, the results will be written to a file in the `src/test/results`
directory.

Example:
```
./ci/run_test_in_docker.sh nasagibs/onearth-test:latest test_mod_mrf.py
```

The output will say 
```
Ran x tests in xs

OK
```
If the tests were all successful 

Refer [here](../../ci/README.md) for information on building the docker image used for testing.

## Setup
These tests assume that OnEarth and its associated utilities are installed. **Test files for mod_* tests must be copied to a directory that Apache has permission to access.**

The tests have additional dependencies from the rest of OnEarth. To install the Python dependencies required by the test scripts, run `sudo pip3 install -r requirements.txt`.

## Running the Tests
Each test script will output a JUnit XML results file. By default, these files are named `*_results.xml`. A different output filename can be specified with the `-o` option, i.e. `python3 test_mod_mrf.py -o output_file.xml`.

**Note also that the mrfgen tests involve the downloading and processing of imagery, so they may take a while to complete. You may experience 'out of memory' errors if running these tests in a VM without enough memory configured.**


--------
## Time Service Tests
1. Tests that a request to timeservice without parameters will return all records
2. Tests that a request to timeservice without parameters will return all records when there are records that use an unsorted set for the :periods key
3. Test time snap for P1Y layer (year)
4. Test time snap for P7D layer (week)
5. Test time snap for P1M layer (month)
6. Test time snap for PT2H layer (hour)
7. Test time snap for PT6M layer (minute)
8. Test time snap for PT6M layer (second)
9. Test invalid layer error
10. Test invalid date error 
11. Test out of range error for periods
12. Test snap with single key parameter (key1)
13. Test best layer to check filename, prefix, date
14. Test snap with multiple key parameter (key1, key2, key3, etc)
15. Test snapping to one of multiple periods
16. Test snapping to one of multiple periods when an unsorted set is used for the :periods key
17. Test requesting a static best layer
18. Test the limit option to return the first *n* periods
19. Test the limit option to return the last *n* periods
20. Test the limit option to return the first *n* periods when *n* is larger than the number of periods
21. Test the limit option to return the last *n* periods when *n* is larger than the number of periods
22. Test the skip option to return periods after the first *s* periods
23. Test that no periods are returned when the skip option is set to a number greater than the number of periods
24. Test using the skip option together with a begin limit
25. Test using the skip option together with a begin limit when an unsorted set is used for the :periods key
26. Test using the skip option with an end limit to skip the last *s* periods
27. Test using the skip and limit options to return the *n* periods after *s* when *n* is larger than the number of priods
28. Test using the skip and limit options to return the last *n* periods after *s* when *n* is larger than the number of periods
29. Test requesting periods between start and end dates
30. Test requesting periods between start and end dates when the start and end dates fall on the start and end bounds of existing periods, respectively.
31. Test requesting periods between start and end dates when there is a single period
32. Test requesting periods when there is a single period spanning a single day and the requested start date occurs before that day.
33. Test requesting periods after a start date
34. Test requesting periods before an end date
35. Test requesting periods when there are no periods that fall between the start and end date range
36. Test requesting periods when there are no periods at all for a layer
37. Test requesting periods between start and end dates when the start and end dates are within periods but do not correspond to dates that data would exist for, causing the start and end dates to be snapped to the next closest time within the periods
38. Test requesting periods between subdaily start and end dates when the start and end dates are within subdaily periods but do not correspond to dates that data would exist for, causing the start and end dates to be snapped to the next closest time within the periods
39. Test requesting periods between start and end dates when the start and end dates are not within any periods and there is an odd number of periods
40. Test requesting periods between start and end dates when the start and end dates are not within any periods and there is an even number of periods
41. Test requesting periods when the start and end dates fall within a period but there exists no valid dates between the start and end dates
42. Test requesting periods for all layers between start and end dates
43. Test requesting periods for all layers while using the limit option to return the first *n* periods
44. Test requesting periods for all layers while using the limit option to return the last *n* periods
45. Test requesting periods between start and end dates while using the limit option to return the first *n* periods
46. Test requesting periods between start and end dates while using the limit option to return the last *n* periods
47. Test multi-unit ISO8601 duration snapping (e.g., P1DT2S, PT59M41S, P1Y2M3DT4H5M6S, P1W2DT3H4M5S)
48. Test multi-unit duration fixed time intervals (durations without years/months like PT1H30M, P1DT12H, PT45M30S)
49. Test multi-unit duration non-fixed intervals (durations with years/months like P1Y1M, P2M1D)
50. Test multi-unit duration edge cases (P0DT1S, PT0H0M1S, P1W)
51. Test a time snapping date request while specifying start and end dates

## Time Utilities Tests
***Contains functional tests for oe_scrape_time.py, oe_periods_configure.py, periods.py, and oe_periods_key_converter.py. For periods.py unit tests, see test_periods.py***
1. Time scrape S3 keys
2. Time scrape local keys
3. Time scrape S3 keys using a layer filter
4. Time scrape S3 inventory
5. Configure a time config from a layer config
6. Configure time configs for layers matching a pattern
7. Configure a `best_config` key
8. Config a `best_layer` key
9. Test period generation with single date
10. Test period generation with two dates
11. Test generation of multiple periods with a single config
12. Test period generation with subdaily
13. Test period generation with multiday
14. Test period generation with monthly
15. Test period generation with 2 monthly dates using DETECT
16. Test period generation with 3 monthly dates using DETECT
17. Test period generation config DETECT everything
18. Test period generation config DETECT/DETECT (start/end)
19. Test period generation config DETECT/DETECT/P5D (start/end/forced-period)
20. Test period generation config DETECT/P10D (all times/forced-period)
21. Test period generation config 2017-01-01/2020-12-01/P8D (all forced)
22. Test period generation with an all-forced config when no dates are available
23. Test period generation with a forced start config
24. Test period generation with a forced start config when the forced start date doesn't exist
25. Test period generation with a forced start config when there's no data after the forced start date
26. Test period generation with a forced end date
27. Test period generation config LATEST-15D/LATEST/P1D
28. Test period generation config LATEST-30D/DETECT/P1D
29. Test period generation config DETECT/LATEST/P1D
30. Test period generation using multiple time configs
31. Test period generation using multiple subdaily configs
32. Test period generation config LATEST-90D/LATEST/PT10M when there are no dates
33. Test period generation with multiple configs with subdaily times with forced periods
34. Test period generation when there's a gap between the earliest date and the rest of the dates and the config is DETECT and the expected interval is P1D
35. Test period generation when there's a gap between the earliest date and the rest of the dates and the config is DETECT and the expected interval is P4D
35. Test period generation when there's a gap between the earliest date and the rest of the dates and the config is DETECT and the expected interval is P8D
36. Test period generation when there's a gap between the earliest date and the rest of the dates and the config is DETECT and the expected interval is P16D
37. Test period generation when there's a gap between the earliest date and the rest of the dates and the config is DETECT and the expected interval is P1M
38. Test period generation when there's a gap between the earliest date and the rest of the dates and the config is DETECT and the expected interval is P3M
39. Test period generation when there's a gap between the earliest date and the rest of the dates and the config is DETECT and the expected interval is PT1S
40. Test period generation when there's a gap between the earliest date and the rest of the dates and the config is DETECT and the expected interval is PT10M
41. Test period generation with multiple forced configs followed by a detected end date config for P8D
42. Test period generation with a forced start config when there are gaps in dates that are skipped due to the forced start
43. Test period generation with a DETECT config when there are 100,000 daily dates
44. Test period generation with a DETECT config when there are 10,000 monthly dates
45. Test period generation for irregularly varying time periods using periods.py's `keep_existing_periods` option
46. Test period generation using periods.py's `start_date`, `end_date`, and `keep_existing_periods` options
47. Test period generation for a layer that has a `copy_dates` key
48. Test period generation for a layer that already has periods stored as an unsorted `set` using `keep_existing_periods`
49. Test period generation for a layer that already has periods stored as an unsorted `set`
50. Test period generation for a layer that already has periods
51. Test ingesting a new date using periods.py
52. Test period generation using periods.py's `find_smallest_interval` option
53. Test converting `periods` keys from an unsorted `set` to a sorted `zset`
54. Test converting `periods` keys from a sorted `zset` to an unsorted `set`
55. Test converting a single layer's `periods` key from a sorted `zset` to an unsorted `set` using oe_periods_key_converter.py's layer filter option
56. Test that default dates are determined based on the latest date available instead of most recent date added.

## Periods.py Unit Tests
1. Test `get_zadd_dict`
2. Test `get_rd_from_interval`
3. Test `get_duration_from_rd`
4. Test `find_periods_and_breaks`
5. Test `calculate_periods_from_config` using a time config of `DETECT`
6. Test `calculate_periods_from_config` using a forced time config
7. Test `calculate_periods_from_config` using a time config with `LATEST`
8. Test `calculate_periods_from_config` with subdaily intervals between datetimes
9. Test `calculate_periods_from_config` when there are no dates
10. Test `calculate_periods_from_config` with a single date
11. Test `calculate_periods_from_config` with irregular intervals between dates
12. Test `calculate_periods_from_config` while using the `start_date` option
13. Test `calculate_periods_from_config` while using the `end_date` option
14. Test `calculate_periods_from_config` with detecting minute intervals
15. Test `calculate_periods_from_config` with the `find_smallest_interval` option
16. Test `calculate_periods_from_config` with subdaily times with irregular intervals and a config of `DETECT/DETECT/PT6M`
17. Test `calculate_layer_periods` while using multiple time configs
18. Test `calculate_layer_periods` while using the `keep_existing_periods` option
19. Test replacing existing period with same start/end while using the `keep_existing_periods` (zset)
20. Test replacing existing period with same start/end while using the `keep_existing_periods` (set)
21. Test `calculate_layer_periods` keeps the latest date as the `:default` key when earlier dates are added afterward
22. Test `calculate_layer_periods` sets the `:default` key for both a layer and its `copy_dates` destination layer
23. Test `calculate_layer_periods` adds a new date to a `copy_dates` destination layer when the source layer already has the date
24. Test `calculate_layer_periods` recalculates periods for a new date that's already in the `:expiration` key
25. Test `calculate_layer_periods` with the `debug` option enables module-level debug output

## oe_best_redis.py Tests
1. Test `calculate_layer_best` with a datetime specified
2. Test `calculate_layer_best` with a datetime specified and no best layer
3. Test `calculate_layer_best` with a datetime specified and multiple source layers
4. Test `calculate_layer_best` with a specified date that doesn't exist in any source layer's `:dates` key
5. Test `recalculate_best` to recalculate an entire `:best` key

## mrfgen Tests:
1. **Paletted PNG-MRF** (`TestMRFGeneration_paletted`)
	* Global input image
	* Geographic projection
	* Paletted PNG input image
	* Paletted MRF-PNG output image
2. **Paletted PNG-MRF with nearest neighbor** (`TestMRFGeneration_paletted_nnb`)
	* Same as test 1 but with nearest neighbor resampling
3. **Non-paletted PNG-MRF** (`TestMRFGeneration_nonpaletted`)
	* Global input image
	* Geographic projection
	* Non-paletted PNG output
4. **Polar JPEG-MRF** (`TestMRFGeneration_polar`)
	* Tiled input images
	* Stereographic Polar North projection
	* JPEG input images
	* MRF-JPEG output image
5. **Polar JPEG-MRF with averaging** (`TestMRFGeneration_polar_avg`)
	* Same as test 4 but with average resampling
6. **Web Mercator JPEG-MRF** (`TestMRFGeneration_mercator`)
	* Global input image in geographic projection
	* Reprojection to web mercator
	* JPEG output
7. **Web Mercator JPEG-MRF with averaging** (`TestMRFGeneration_mercator_avg`)
	* Same as test 6 but with average resampling
8. **Geographic PNG-MRF using granule input files** (`TestMRFGeneration_granule`)
 	* Granule input images with global coverage
	* Native geographic projection
	* Generate initial empty MRF with nocopy option
	* Insert into existing MRF
	* Create MRF with single granule
	* Create MRF composite image with multiple granules
	* Blend input images
	* Use z-levels
		* Add image to new z-level
		* Add image to existing z-level
		* Add image to multiple z-levels
9. **Web Mercator PNG-MRF using granule input files** (`TestMRFGeneration_granule_webmerc`)
	* Granule input images with partial coverage
	* Reprojection to web mercator
	* No blending of input images
	* Automatic creation of empty MRF
10. **Tiled geographic JPEG-MRF with z-level and time** (`TestMRFGeneration_tiled_z`)
	* Tiled input images
	* RGBA TIFF input images
	* Use single z-level
	* Use time (hh:mm:ss)
	* Use zdb lookup
11. **Non-paletted with colormap** (`TestMRFGeneration_nonpaletted_colormap`)
	* Non-paletted input with colormap application
12. **Email notification** (`TestMRFGeneration_email_notification`)
	* Tests email notification functionality
13. **Mixed projections** (`TestMRFGeneration_mixed_projections`)
	* Input images with different projections
14. **Antimeridian crossing** (`TestMRFGeneration_antimeridian_crossing`)
	* Input images that cross the antimeridian
15. **JPNG (JPEG+PNG) MRF** (`TestMRFGeneration_jpng`)
	* Mixed JPEG and PNG input handling
16. **ZenJPEG MRF** (`TestMRFGeneration_zenjpeg`)
	* ZenJPEG compression (JPEG with Zen masking)
	* RGB+Alpha input
17. **Brunsli compression enabled** (`TestMRFGeneration_brunsli_on`)
	* Brunsli-compressed JPEG output
18. **Brunsli compression disabled** (`TestMRFGeneration_brunsli_off`)
	* Standard JPEG output (Brunsli explicitly disabled)
19. **ZenJPEG with Brunsli** (`TestMRFGeneration_zenjpeg_brunsli`)
	* Combined ZenJPEG and Brunsli compression
20. **Default nocopy behavior** (`TestMRFGeneration_defaultnocopy`)
	* Tests default nocopy MRF generation
21. **Angstrom Exponent layer** (`TestMRFGeneration_Angstrom_Exponent`)
	* Specific layer type testing
22. **Background fill** (`TestMRFGeneration_background`)
	* Tests background fill functionality
23. **RGBA to Paletted conversion** (`TestRGBA2Pal`)
	* Converts RGBA to paletted format
24. **OPERA antimeridian crossing** (`TestMRFGeneration_opera_antimeridian_crossing`)
	* OPERA-specific antimeridian handling
25. **ZenJPEG grayscale+alpha** (`TestMRFGeneration_zenjpeg_grayscale_alpha`)
	* Tests grayscale+alpha (2-band) TIFF input

## RGB PNG To PAL PNG Tests:
1. Large image
2. Small image
3. RGBAPal image
4. RGB (No-Alpha) image with one missing color 
5. Small image with 1 missing color
6. Small image with 101 missing color
7. Small image with no matching colors
8. Small image with mismatched transparency
9. Small image with invalid fill value
10. GeoTIFF image

## MRF Conversion Tests (`convert_mrf.py`):

Tests the MRF conversion tool for converting between PNG, standard JPEG (ZenJPEG), and Brunsli-compressed JPEG formats.

**Test Data:**
- Source MRF: `convert_mrf_files/source_png_mrf/` - Paletted PNG MRF with overviews
- Expected outputs: `convert_mrf_files/expected/` - Reference MRF metadata files for validation

**Local Conversion Tests:**
1. **PNG → ZenJPEG (standard JPEG)**: Fast conversion using `gdal_translate`
   - Verifies data and index checksums
   - Validates tile count and file sizes
   - Checks MRF metadata against expected reference

2. **PNG → Brunsli ZenJPEG**: Tile-by-tile conversion with Brunsli compression
   - Converts base tiles and regenerates overviews using `gdaladdo`
   - Validates data checksum and MRF metadata

3. **ZenJPEG → Brunsli ZenJPEG**: Lossless JPEG to Brunsli conversion
   - Converts all tiles including existing overviews
   - Verifies output matches PNG→Brunsli data size
   - Validates data checksum (should match Test 2)
   - Note: Index checksum differs from Test 2 due to different overview handling

4. **Brunsli ZenJPEG → ZenJPEG (round-trip)**: Lossless Brunsli to JPEG decompression
   - Verifies round-trip produces identical output to original ZenJPEG
   - Validates both data and index checksums match Test 1

5. **MRF Metadata Consistency**: Validates MRF XML metadata files
   - Compares generated MRF files against expected reference files
   - Ensures consistent metadata structure across all conversion paths

**Unit Tests:**

6. **apply_alpha_mask_to_grayscale**: Tests the helper function for grayscale+alpha PNG handling
   - Creates synthetic 10×10 test data with transparent pixels, black opaque pixels, and normal pixels
   - Verifies transparent pixels (alpha=0) become 0 for Zen mask
   - Verifies black opaque pixels (gray=0, alpha>0) become 1 (visually black but not transparent)
   - Verifies normal pixels (gray>0, alpha>0) keep their original values
   - Validates single-band output and proper file handling
   - Tests the Zen mask workaround where value=0 means transparent

**S3 Conversion Test:**

7. **S3 Input → S3 Output**: Tests S3 support using moto to mock AWS S3
   - Uploads test MRF to mock S3 bucket
   - Downloads MRF from S3 input location (`s3://bucket/input/`)
   - Performs PNG → JPEG conversion
   - Uploads results to S3 output location (`s3://bucket/output/`)
   - Verifies all files (.mrf, .idx, .pjg) present in S3 output bucket

## vectorgen Tests:
1. MVT MRF generation from single shapefile
2. MVT MRF generation from single GeoJSON
3. MVT MRF generation from single GeoJSON with polygon features
4. MVT MRF generation from multiple shapefiles
5. MVT MRF generation from multiple GeoJSON
6. MVT MRF generation with specified overview levels
7. MVT MRF generation with specified feature reduce rate
8. MVT MRF generation with specified cluster reduce rate
9. MVT MRF generation with feature filters
10. MVT MRF generation with overview filters
11. Shapefile generation from single GeoJSON 
12. Shapefile generation from single GeoJSON with polygon features
13. Shapefile generation with differing `<target_epsg>` and `<source_epsg>`
14. Cloud-optimized shapefile generation using `<cloud_optimized_shapefile>`
15. GeoJSON generation from single GeoJSON
16. Shapefile generation from multiple GeoJSON using `<input_files>` (not in use: commented out)
17. Shapefile generation from multiple GeoJSON using `<input_dir>` (not in use: commented out)
18. Shapefile generation from multiple shapefiles (not in use: commented out)
19. MVT MRF generation with differing `<target_epsg>` and `<source_epsg>` (not in use: commented out)





## Legend Tests:

Tests legends in horizontal and vertical formats as PNGs and SVGs using various GIBS colormaps. The list of colormaps are configured in this [file](legends_test_data/colormaps.json).

## Sync S3 Tests:

1. Downloading configs from an S3 bucket to an empty directory
2. Downloading a config from an S3 bucket to a directory that already contains some of the S3 bucket's configs
3. Deleting a config from a directory when the config isn't in the S3 bucket
4. Downloading a config from S3 and deleting a config that isn't in the S3 bucket
5. Performing a dry run of syncing configs using the `-n` (`--dry-run`) argument
6. Overwriting configs that already exist in the directory using the `-f` (`--force`) argument
7. Downloading IDX files from an S3 bucket to an empty directory
8. Downloading IDX files from an S3 bucket to a directory that already contains some of the S3 bucket's IDX files
9. Deleting IDX files from a directory that aren't found in the S3 bucket
10. Downloading IDX files to a directory from S3 and deleting IDX files from the directory that aren't found in the S3 bucket
11. Performing a dry run of syncing IDX files using the `-n` (`--dry-run`) argument
12. Overwriting IDX files that already exist in the directory using the `-f` (`--force`) argument
13. Overwriting IDX files whose checksums do not match those of corresponding files in S3 using the `-c` (`--checksum`) argument
14. Leaving all configs in a directory untouched when syncing with an empty S3 bucket
15. Leaving all IDX files in a directory untouched when syncing with an empty S3 bucket
16. Downloading shapefiles from an S3 bucket to an empty directory
17. Downloading shapefiles from an S3 bucket to a directory that already contains some of the S3 bucket's shapefiles
18. Downloading shapefiles to a directory from S3 and deleting shapefiles from the directory that aren't found in the S3 bucket
19. Performing a dry run of syncing shapefiles using the `-n` (`--dry-run`) argument
20. Overwriting shapefiles that already exist in the directory using the `-f` (`--force`) argument

## mod_wmts_wrapper Tests

### REST URL Validation

Tests that malformed REST-style WMTS tile requests (`LAYER/STYLE/TIME/TMS/Z/X/Y.ext`) return the correct WMTS error response.

1. **`test_REST_bad_layer`** -- Returns `LAYER does not exist` for an unknown layer name
2. **`test_REST_bad_style`** -- Returns `STYLE is invalid for LAYER` for an unknown style name
3. **`test_REST_bad_tilematrixset`** -- Returns `TILEMATRIXSET is invalid for LAYER` when a valid date is provided but the TMS name is unrecognized
4. **`test_REST_missing_time_returns_tms_error`** -- Returns `TILEMATRIXSET is invalid for LAYER` when the TIME parameter is omitted entirely from a date-enabled layer URL (e.g., `LAYER/default/bad_tms/Z/X/Y.jpg` instead of `LAYER/default/TIME/TMS/Z/X/Y.jpg`)
5. **`test_REST_malformed_time_returns_time_error`** -- Returns `Invalid time format, must be YYYY-MM-DD or YYYY-MM-DDThh:mm:ssZ` when a TIME value is present but does not match the expected format (e.g., `2020-01-6` with a single-digit day)
6. **`test_REST_invalid_tilematrix`** -- Returns `TILEMATRIX is out of range` for a Z value exceeding the layer maximum
7. **`test_REST_bad_tilematrix_value`** -- Returns `TILEMATRIX is not a valid integer` for a non-integer Z value
8. **`test_REST_bad_tilematrix_range`** -- Returns `TILEMATRIX is out of range` for a Z value exceeding the layer maximum
9. **`test_REST_row_out_of_range`** -- Returns `TILEROW is out of range` for a row value exceeding the layer maximum
10. **`test_REST_bad_tilerow_value`** -- Returns `TILEROW is not a valid integer` for a non-integer row value
11. **`test_REST_tilecol_out_of_range`** -- Returns `TILECOL is out of range` for a column value exceeding the layer maximum
12. **`test_REST_bad_tilecol_value`** -- Returns `TILECOL is not a valid integer` for a non-integer column value
13. **`test_REST_bad_format`** -- Returns `FORMAT is invalid for LAYER` for an unrecognized file extension
14. **`test_REST_bad_url`** -- Returns `LAYER does not exist` for a structurally invalid URL (too few path segments)

### KvP (Key-Value Pair) Validation

Tests that KvP-style WMTS requests with missing or invalid parameters return the correct WMTS error response.

**Missing parameters:**

1. **`test_kvp_missing_request`** -- Returns `Missing REQUEST parameter` when REQUEST is absent
2. **`test_kvp_missing_service`** -- Returns `Missing SERVICE parameter` when SERVICE is absent
3. **`test_kvp_missing_version`** -- Returns `Missing VERSION parameter` when VERSION is absent
4. **`test_kvp_missing_layer`** -- Returns `Missing LAYER parameter` when LAYER is absent
5. **`test_kvp_missing_format`** -- Returns `Missing FORMAT parameter` when FORMAT is absent
6. **`test_kvp_missing_tilematrixset`** -- Returns `Missing TILEMATRIXSET parameter` when TILEMATRIXSET is absent
7. **`test_kvp_missing_tilematrix`** -- Returns `Missing TILEMATRIX parameter` when TILEMATRIX is absent
8. **`test_kvp_missing_tilerow`** -- Returns `Missing TILEROW parameter` when TILEROW is absent
9. **`test_kvp_missing_tilecol`** -- Returns `Missing TILECOL parameter` when TILECOL is absent

**Invalid parameters:**

10. **`test_kvp_bad_service`** -- Returns `Unrecognized service` for an unrecognized SERVICE value
11. **`test_kvp_bad_request`** -- Returns `The request type is not supported` (HTTP 501) for an unsupported REQUEST operation
12. **`test_kvp_bad_version`** -- Returns `VERSION is invalid` for an unrecognized VERSION value
13. **`test_kvp_bad_layer`** -- Returns `LAYER does not exist` for an unknown LAYER value
14. **`test_kvp_bad_style`** -- Returns `STYLE is invalid for LAYER` for an unrecognized STYLE value
15. **`test_kvp_bad_format`** -- Returns `FORMAT is invalid for LAYER` for a format not supported by the layer
16. **`test_kvp_bad_tilematrixset`** -- Returns `TILEMATRIXSET is invalid for LAYER` for an unrecognized TILEMATRIXSET value
17. **`test_kvp_bad_tilematrix_value`** -- Returns `TILEMATRIX is not a valid integer` for a non-integer TILEMATRIX value
18. **`test_kvp_bad_tilerow_value`** -- Returns `TILEROW is not a valid integer` for a non-integer TILEROW value
19. **`test_kvp_bad_tilecol_value`** -- Returns `TILECOL is not a valid integer` for a non-integer TILECOL value
20. **`test_kvp_invalid_tilematrix_`** -- Returns `TILEMATRIX is out of range` for a TILEMATRIX value exceeding the layer maximum
21. **`test_kvp_tilerow_out_of_range`** -- Returns `TILEROW is out of range` for a TILEROW value exceeding the layer maximum
22. **`test_kvp_tilecol_out_of_range`** -- Returns `TILECOL is out of range` for a TILECOL value exceeding the layer maximum
23. **`test_kvp_bad_time_format`** -- Returns `Invalid time format, must be YYYY-MM-DD or YYYY-MM-DDThh:mm:ssZ` for a malformed TIME value
24. **`test_kvp_bad_time_out_of_range`** -- Returns HTTP 404 when a valid TIME value falls outside the layer's available date range

### Tile Handling

Tests that valid tile requests return the expected tile data and response headers.

**mod_mrf tiles:**

1. **`test_mod_mrf_nodate_tile`** -- Requests a tile from a static (no-date) MRF layer and verifies the tile contents
2. **`test_mod_mrf_date_tile_default`** -- Requests a tile using `time=default` from a date-enabled MRF layer and verifies the tile contents
3. **`test_mod_mrf_date_tile`** -- Requests tiles from a date-enabled MRF layer using specific dates (`2012-01-01`, `2015-01-01`) and verifies tile contents
4. **`test_mod_mrf_datetime_milliseconds_tile`** -- Requests tiles via REST using full datetime strings with milliseconds (e.g., `2012-01-01T12:00:00.000Z`); verifies milliseconds are stripped and correct tile is returned
5. **`test_kvp_mod_mrf_datetime_milliseconds_tile`** -- Same as above but using KvP request format
6. **`test_mod_mrf_nodate_tile_headers`** -- Verifies that response headers for a no-date layer contain correct `Layer-Identifier` and `Layer-Time` values
7. **`test_mod_mrf_defaultdate_tile_headers`** -- Verifies response headers when `time=default`; `Layer-Time-Actual` should be the most recent available date
8. **`test_mod_mrf_date_tile_headers`** -- Verifies response headers for a specific date request; `Layer-Time-Request` reflects the requested date, `Layer-Time-Actual` reflects the snapped date
9. **`test_mod_mrf_best_tile_headers`** -- Verifies response headers when a "best available" layer is used; `Layer-Identifier-Actual` reflects the best-layer name
10. **`test_mod_mrf_date_tile_yeardir`** -- Requests tiles from a date-enabled MRF layer using a year-directory (`YYYY/`) storage layout and verifies tile contents
11. **`test_mod_mrf_date_tile_daydir`** -- Requests tiles from a date-enabled MRF layer using a day-of-year directory (`YYYY/DDD/`) storage layout and verifies tile contents
12. **`test_mod_mrf_date_out_of_range`** -- Verifies that requesting a tile with a date outside the layer's available range returns HTTP 404

**mod_reproject tiles:**

13. **`test_mod_reproject_nodate_tile`** -- Requests a tile from a static (no-date) reprojection layer and verifies tile contents
14. **`test_mod_reproject_default_tile`** -- Requests a tile using `time=default` from a date-enabled reprojection layer and verifies tile contents
15. **`test_mod_reproject_date_tile`** -- Requests tiles from a date-enabled reprojection layer using specific dates and verifies tile contents
16. **`test_mod_reproject_paletted_empty_source_tile`** -- Requests a reprojected one-band paletted PNG containing an empty source page and verifies the output is 256x256, preserves the palette format, and uses the transparent nodata index instead of palette index 0

**ZenJPEG and Brunsli tiles:**

17. **`test_zenjpeg_source_mrf_date_yeardir_tile`** -- Requests a tile served from a ZenJPEG source MRF with a year-directory layout and verifies tile contents
18. **`test_zenjpeg_convert_mrf_date_yeardir_tile`** -- Requests a tile from a ZenJPEG-to-PNG converted MRF with a year-directory layout and verifies tile contents
19. **`test_brunsli_mrf_date_yeardir_tile_REST`** -- Requests a Brunsli-compressed MRF tile via REST with a year-directory layout and verifies tile contents
20. **`test_brunsli_mrf_date_yeardir_tile_kvp`** -- Requests a Brunsli-compressed MRF tile via KvP (with a millisecond timestamp) and verifies tile contents

## WMTS/TWMS Helper Scripts Tests:

1. Converting from a Tiled WMS box to WMTS tile using `twmsbox2wmts.py`
2. Converting from a Tiled WMS box to WMTS tile using `twmsbox2wmts.py` with a specified `--tilesize`
3. Converting from a WMTS tile to a Tiled WMS box using `wmts2twmsbox.py` with the `--scale_denominator` option
4. Converting from a WMTS tile to a Tiled WMS box using `wmts2twmsbox.py` with the `--scale_denominator` option and a specified `--tilesize`
5. Converting from a WMTS tile to a Tiled WMS box using `wmts2twmsbox.py` with the `--top_left_bbox` option
6. Using both scripts to convert from a Tiled WMS box to a WMTS tile and back to a Tiled WMS box, using the `--scale_denominator` option for `wmts2twmsbox.py`
7. Using both scripts to convert from a Tiled WMS box to a WMTS tile and back to a Tiled WMS box, using the `--top_left_bbox` option for `wmts2twmsbox.py`
8. Using both scripts to convert from a Tiled WMS box to a WMTS tile and back to a Tiled WMS box, using a specified `--tilesize` for each script and the `--top_left_bbox` option for `wmts2twmsbox.py`
9. Using both scripts to convert from a WMTS tile to a Tiled WMS box and back to a WMTS tile, using the `--scale_denominator` option for `wmts2twmsbox.py`
10. Using both scripts to convert from a WMTS tile to a Tiled WMS box and back to a WMTS tile, using a specified `--tilesize` for each script and the `--scale_denominator` option for `wmts2twmsbox.py`
11. Using both scripts to convert from a WMTS tile to a Tiled WMS box and back to a WMTS tile, using the `--top_left_bbox` option for `wmts2twmsbox.py`

## `oe_validate_palette.py` Tests:

1. Validating a colormap with a corresponding image that matches the colormap using the `--match_index` option
2. Validating a colormap with a corresponding image that matches the colormap
3. Validating a colormap with a corresponding image that matches the colormap using the `--ignore_colors` option
4. Validating a colormap with a corresponding image that matches the colormap using the `--fill_value` option
5. Correctly failing to validate a colormap with a non-corresponding image that doesn't match the colormap using the `--match_index` option
6. Correctly failing to validate a colormap with a non-corresponding image that doesn't match the colormap
7. Correctly failing to validate a colormap with a non-corresponding image that doesn't match the colormap using the `--ignore_colors` option
8. Correctly failing to validate a colormap with a non-corresponding image that doesn't match the colormap using the `--fill_value` option

## `colormap2vrt.py` Tests:

1. Merging a colormap with a VRT file to create a new VRT file.
2. Merging a colormap with a VRT file using the `--transparent` option to create a new VRT file.

## Empty Tile Generation Tests

The following test cases for `oe_generate_empty_tile.py` are defined in this [file](empty_tiles_test_data/colormaps.json):
1. Generating an empty tile from [ColorMap_v1.2_Sample.xml](empty_tiles_test_data/ColorMap_v1.2_Sample.xml)
2. Generating an empty tile from [SampleColorMap_v1.2_ContinuousAndClass.xml](empty_tiles_test_data/SampleColorMap_v1.2_ContinuousAndClass.xml)
3. Generating an empty tile using the `--height` and `--width` options
4. Generating an empty tile using the `--width` option
5. Generating an empty tile using the `--type rgba` option

## Colormap to HTML/SLD Tests

1. Converting a colormap to HTML using `colorMaptoHTML_v1.0.py`
2. Converting a colormap to HTML using `colorMaptoHTML_v1.3.py`
3. Converting a colormap to a v1.0.0 SLD using `colorMaptoSLD.py` with `-s 1.0.0`
4. Converting a colormap that has its "No Data" colormap listed first to a v1.1.0 SLD using `colorMaptoSLD.py` with `-s 1.1.0`
5. Converting a colormap that has its "No Data" colormap listed last to a v1.1.0 SLD using `colorMaptoSLD.py` with `-s 1.1.0`
6. Converting a v1.0.0 SLD to a colormap using `SLDtoColorMap.py`
7. Converting a v1.0.0 SLD to a colormap using `SLDtoColorMap.py` with the `--offset` and `--factor` options
8. Converting a v1.0.0 SLD to a colormap using `SLDtoColorMap.py` with the `--precision` option
9. Converting a v1.1.0 SLD to a colormap using `SLDtoColorMap.py`
10. Converting a v1.1.0 SLD to a colormap using `SLDtoColorMap.py` with the `--offset` and `--factor` options
11. Converting a v1.1.0 SLD to a colormap using `SLDtoColorMap.py` with the `--precision` option
12. Converting a v1.1.0 SLD to a colormap using `SLDtoColorMap.py` with the `--densify` option with `r` specified for "ramp"


## mod_wmts_wrapper Tests

The following tests are implemented in `test_mod_wmts_wrapper.py`:

**REST API Error Tests:**
1. **test_REST_bad_layer**: Invalid layer name
2. **test_REST_bad_style**: Invalid style parameter
3. **test_REST_bad_tilematrixset**: Invalid tile matrix set
4. **test_REST_invalid_tilematrix**: Tile matrix out of range
5. **test_REST_bad_tilematrix_value**: Non-integer tile matrix value
6. **test_REST_bad_tilematrix_range**: Tile matrix exceeds maximum
7. **test_REST_row_out_of_range**: Tile row out of range
8. **test_REST_bad_tilerow_value**: Non-integer tile row value
9. **test_REST_tilecol_out_of_range**: Tile column out of range
10. **test_REST_bad_tilecol_value**: Non-integer tile column value
11. **test_REST_bad_format**: Invalid format parameter
12. **test_REST_bad_url**: Malformed REST URL

**KVP (Key-Value Pair) Error Tests:**
13. **test_kvp_missing_request**: Missing REQUEST parameter
14. **test_kvp_missing_service**: Missing SERVICE parameter
15. **test_kvp_missing_version**: Missing VERSION parameter
16. **test_kvp_missing_layer**: Missing LAYER parameter
17. **test_kvp_missing_format**: Missing FORMAT parameter
18. **test_kvp_missing_tilematrixset**: Missing TILEMATRIXSET parameter
19. **test_kvp_missing_tilematrix**: Missing TILEMATRIX parameter
20. **test_kvp_missing_tilerow**: Missing TILEROW parameter
21. **test_kvp_missing_tilecol**: Missing TILECOL parameter
22. **test_kvp_bad_service**: Invalid SERVICE parameter
23. **test_kvp_bad_request**: Invalid REQUEST parameter
24. **test_kvp_bad_version**: Invalid VERSION parameter
25. **test_kvp_bad_layer**: Invalid LAYER parameter
26. **test_kvp_bad_style**: Invalid STYLE parameter
27. **test_kvp_bad_format**: Invalid FORMAT parameter
28. **test_kvp_bad_tilematrixset**: Invalid TILEMATRIXSET parameter
29. **test_kvp_bad_tilematrix_value**: Non-integer TILEMATRIX value
30. **test_kvp_bad_tilerow_value**: Non-integer TILEROW value
31. **test_kvp_bad_tilecol_value**: Non-integer TILECOL value
32. **test_kvp_invalid_tilematrix_**: Invalid TILEMATRIX range
33. **test_kvp_tilerow_out_of_range**: TILEROW out of range
34. **test_kvp_tilecol_out_of_range**: TILECOL out of range
35. **test_kvp_bad_time_format**: Invalid time format
36. **test_kvp_bad_time_out_of_range**: Time parameter out of range

**mod_mrf Tile Request Tests:**
37. **test_mod_mrf_nodate_tile**: Static layer tile request
38. **test_mod_mrf_date_tile_default**: Date-based layer with default date
39. **test_mod_mrf_date_tile**: Date-based layer with specified date
40. **test_mod_mrf_datetime_milliseconds_tile**: Datetime with milliseconds (REST)
41. **test_kvp_mod_mrf_datetime_milliseconds_tile**: Datetime with milliseconds (KVP)
42. **test_mod_mrf_nodate_tile_headers**: Verify headers for static layer
43. **test_mod_mrf_defaultdate_tile_headers**: Verify headers for default date
44. **test_mod_mrf_date_tile_headers**: Verify headers for date-based layer
45. **test_mod_mrf_best_tile_headers**: Verify headers for best layer
46. **test_mod_mrf_date_tile_yeardir**: Date-based layer with year directory structure
47. **test_mod_mrf_date_tile_daydir**: Date-based layer with day directory structure
48. **test_mod_mrf_date_out_of_range**: Date parameter out of valid range

**mod_reproject Tile Request Tests:**
49. **test_mod_reproject_nodate_tile**: Static reprojected layer tile
50. **test_mod_reproject_default_tile**: Reprojected layer with default date
51. **test_mod_reproject_date_tile**: Reprojected layer with specified date

**ZenJPEG and Brunsli Tests:**
52. **test_zenjpeg_source_mrf_date_yeardir_tile**: ZenJPEG source layer tile
53. **test_zenjpeg_convert_mrf_date_yeardir_tile**: ZenJPEG conversion to PNG
54. **test_zenjpeg_convert_mrf_date_yeardir_tile_jpeg**: ZenJPEG passthrough for non-transparent tiles
55. **test_brunsli_mrf_date_yeardir_tile_REST**: Brunsli-compressed tile (REST)
56. **test_brunsli_mrf_date_yeardir_tile_kvp**: Brunsli-compressed tile (KVP)

## mapserver Tests

The following 49 tests are implemented in `test_mapserver.py`, in source order. They exercise WMS/WFS requests through MapServer, including time handling, vector/shapefile layers, group layers, reprojection, format conversion, and error responses.

1. **`test_request_wms_no_time_jpg`**: Request a current JPEG without `TIME`.
2. **`test_request_wms_no_time_png`**: Request a current PNG without `TIME`.
3. **`test_request_wms_default_time_jpg`**: Request a JPEG using `TIME=default`.
4. **`test_request_wms_default_time_png`**: Request a PNG using `TIME=default`.
5. **`test_request_wms_date_layer`**: Request a dated tile from a year-based layer.
6. **`test_request_wms_date_range_layer`**: Request a tile using a date range.
7. **`test_request_wms_date_range__interval_layer`**: Request a tile using a date range with an interval.
8. **`test_request_wms_date_url_encoded_layer`**: Request a tile using a URL-encoded datetime range.
9. **`test_wms_get_capabilities_1_1_1`**: Validate WMS 1.1.1 GetCapabilities output.
10. **`test_wms_get_capabilities_1_3_0`**: Validate WMS 1.3.0 GetCapabilities output.
11. **`test_wfs_get_capabilities_2_0_0`**: Validate WFS 2.0.0 GetCapabilities output.
12. **`test_wms_get_capabilities_version_error`**: Reject an unsupported WMS GetCapabilities version.
13. **`test_wfs_get_capabilities_version_error`**: Reject an unsupported WFS GetCapabilities version.
14. **`test_request_wms_layer_error`**: Handle an unknown WMS layer.
15. **`test_request_wms_datetime_with_regular_time`**: Request multiple layers using subdaily and daily time values.
16. **`test_request_wms_with_milliseconds`**: Request a subdaily time containing milliseconds and verify they are ignored.
17. **`test_request_wms_datesnap`**: Snap a requested date to an available date.
18. **`test_request_wms_datesnap_multilayer`**: Snap a date for multiple layers.
19. **`test_request_wms_datesnap_outofrange`**: Handle a datesnap request outside the available range.
20. **`test_request_wms_datesnap_some_layers_outofrange`**: Handle a multilayer datesnap request where only some layers are out of range.
21. **`test_request_wms_reprojection`**: Request a dated layer reprojected from EPSG:4326 to EPSG:3857.
22. **`test_request_wms_reprojection_multilayer`**: Request multiple layers reprojected to EPSG:3857.
23. **`test_request_wms_subdaily_timesnap`**: Snap a subdaily time to an available datetime.
24. **`test_request_wms_from_vector`**: Render a time-enabled vector source as an image.
25. **`test_request_wfs_geojson`**: Request GeoJSON from a vector source.
26. **`test_request_wfs_csv`**: Request CSV from a vector source.
27. **`test_request_wfs_geojson_with_time`**: Request time-filtered GeoJSON from a vector source.
28. **`test_request_wfs_csv_with_time`**: Request time-filtered CSV from a vector source.
29. **`test_request_wms_baddate`**: Handle an invalid calendar date.
30. **`test_request_wms_badtime`**: Reject an invalid time value with an XML error response.
31. **`test_request_wms_no_layer_error`**: Handle a GetMap request with no layers.
32. **`test_request_wms_multilayer`**: Render multiple layers in one GetMap request.
33. **`test_request_wms_getlegendgraphic`**: Request a WMS GetLegendGraphic response.
34. **`test_request_group_layer`**: Render an OrbitTracks group and verify its underlying Points and Lines layers.
35. **`test_wms_status`**: Render the raster and vector status layers together.
36. **`test_wms_no_wmscgi`**: Rewrite a WMS request that omits `wms.cgi`.
37. **`test_wms_getlegendgraphic_with_wmscgi`**: Request a legend using a URL containing `wms.cgi`.
38. **`test_wms_getlegendgraphic_no_wmscgi`**: Rewrite and serve a legend request that omits `wms.cgi`.
39. **`test_request_missing_shapefile`**: Verify the response for a vector layer whose shapefile is missing.
40. **`test_request_zenjpeg_convert_jpeg`**: Render a ZenJPEG layer as JPEG.
41. **`test_request_zenjpeg_convert_png`**: Render a ZenJPEG layer as PNG.
42. **`test_request_zenjpeg_convert_multilayer_png`**: Render a ZenJPEG layer with another layer as PNG.
43. **`test_request_zenjpeg_source_jpeg`**: Reject a direct request for a ZenJPEG source layer when appropriate.
44. **`test_request_brunsli_zenjpeg_convert_png`**: Render a Brunsli-ZenJPEG layer as PNG.
45. **`test_request_invalid_getmap_format`**: Reject an invalid WMS GetMap format.
46. **`test_request_invalid_getfeature_format`**: Reject an invalid WFS GetFeature output format.
47. **`test_request_brunsli_jpeg`**: Render a Brunsli-compressed layer as JPEG.
48. **`test_wms_static_best_shapefile`**: Render a static best layer from a shapefile.
49. **`test_wms_group_layer_with_shapefile`**: Render a WMS group containing a shapefile layer and resolve its runtime shapefile path.

## image_compare.py Tests

The following tests are implemented in `test_image_compare.py`:

1. **test_identical_png**: Identical PNG images (pixel comparison)
2. **test_different_png**: Different PNG images (pixel comparison, diff image generated)
3. **test_identical_jpeg**: Identical JPEG images (pixel comparison)
4. **test_different_jpeg**: Different JPEG images (pixel comparison, diff image generated)
5. **test_identical_tiff**: Identical TIFF images (pixel comparison)
6. **test_different_tiff**: Different TIFF images (pixel comparison, diff image generated)
7. **test_text_compare_identical**: Identical text files (text comparison)
8. **test_text_compare_different**: Different text files (text comparison)
9. **test_binary_compare_identical**: Identical binary files (binary comparison)
10. **test_binary_compare_different**: Different binary files (binary comparison)
11. **test_corrupt_image_fallback**: Corrupt image files, fallback to text (identical)
12. **test_corrupt_image_fallback_different**: Corrupt image files, fallback to text (different)
13. **test_corrupt_image_fallback_binary_identical**: Corrupt image files, fallback to binary (identical)
14. **test_corrupt_image_fallback_binary_different**: Corrupt image files, fallback to binary (different)
15. **test_svg_identical**: Identical SVG files, compared as text and as rendered images
16. **test_svg_different**: Different SVG files, compared as text and as rendered images (diff image generated)
17. **test_lerc_identical**: Identical LERC-compressed TIFF images (pixel comparison using GDAL)
18. **test_lerc_different**: Different LERC-compressed TIFF images (pixel comparison using GDAL, diff image generated)
