# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Release notes for versions prior to 2.10.0 are available on the
[GitHub Releases](https://github.com/nasa-gibs/onearth/releases) page.

## [Unreleased]

## [2.11.0] - 2026-11-02

### Added
- Group layer support in the WMS time service (`wms_time_service.lua`) and
  `oe2_wms_configure.py`
- Legend generation enhancements; WMTS GetCapabilities now advertises a PNG
  legend fallback alongside SVG legends
- Native arm64 support across the Docker build, deps, test, tools and WMS
  images
- Tests for `oe_sync_s3_shapefiles.py` and for reprojecting paletted PNGs
- SLIM best-practice project documents and tooling: CONTRIBUTING, CHANGELOG,
  SECURITY and TESTING docs, GitHub issue/PR templates, Dependabot config,
  pre-commit hooks (detect-secrets, Grype), and a modernized secrets-scan
  workflow (TruffleHog v3 + Gitleaks)
- `MS_DEBUGLEVEL`, `CPL_DEBUG` and `PROJ_DEBUG` environment variables for the
  onearth-wms container. They are applied to the mapfile headers and passed to
  mapserv.fcgi processes, and invalid values fall back to the defaults (`0`/`OFF`)
- `oe_sync_s3_configs.py` now syncs `.brn` files
- Documentation on WMS container disk usage in production, including tmpfs and
  log driver settings

### Changed
- Replaced Redis with Valkey packages and Python client libraries
- The onearth-tools and onearth-test containers now run as the non-root
  `www-data` user, matching the service images
- Reduced disk and inode usage in the WMS container:
  - MapServer, GDAL and PROJ debug output is now off by default in the sample
    and oe-status mapfile headers
  - The MapServer error log and `cron_jobs.log` now rotate hourly, and also
    whenever they grow past 100M (checked every 10 minutes)
  - Files in `/tmp` older than 60 minutes are cleaned up
  - `FcgidProcessLifetime` is set to 1800 seconds
  - Stale mod_fcgid sockets are removed on startup
  - docker-compose mounts `/run/httpd` as tmpfs and caps json-file log sizes
- WMS container restarts no longer duplicate cron entries, and `cron_jobs.log`
  is now appended to instead of overwritten
- Removed the `requirements.txt` pip install from the WMS Dockerfile
- mrfgen and vectorgen (`oe_json_to_uvtile.py`) no longer depend on Pillow;
  alpha compositing and PNG output now use NumPy and GDAL
- Bumped urllib3 to 2.8.0, cairosvg to 2.9.1, Pillow to 13.0.0, setuptools to
  84.2.1, rasterio to 1.4.4, valkey-compat-redis to 8.0.11, Go to 1.27.2, and
  supercronic to 0.2.51, and updated drifted package pins in the onearth-tools
  image
- `local-mrf-import-and-test` now requires Python 3.12+ and Pillow 13+
- All Docker image healthchecks now use exec form and discard the response
  body, so URLs are no longer parsed by a shell and `docker inspect` no longer
  stores tile/response bytes in the health log
- Both docker-compose files now set `init: true` on all running services, so
  orphaned processes are reaped and containers stop promptly on SIGTERM
- The time service now logs through Python `logging` instead of `print()`.
  Per-request timing (`step=...`) and Redis mode/scan messages are only logged
  when `DEBUG_LOGGING=true`, so routine requests no longer fill the Apache
  error log with `[wsgi:error]` entries; warnings and errors are still logged
- Removed unused imports from the time service

### Fixed
- Reprojecting paletted PNGs no longer produces unexpectedly opaque tiles
- Patched MapServer to fix a `wms.cgi` segfault when fcgid recycles a process
- `mod_wmts_wrapper` and `mod_convert` only strip a real time-service-appended
  date (`YYYYDDDhhmmss`) from the filename when computing
  `Layer-Identifier-Actual`
- Layers served through `mod_convert` now return the `Layer-Identifier-Request`, `Layer-Identifier-Actual`,
  `Layer-Time-Request` and `Layer-Time-Actual` response headers
- Several edge cases in `periods.py` when copying dates: a date already
  present on one key no longer skips the others, and the default date is now
  read from and written to the right keys
- Moto server hang in `test_sync_s3.py`
- Static vector layers are now served over WMS from the shapefile named by
  `data_file_uri`; the mapfile no longer appends the time service's
  `PREFIX`/`SHAPEFILE` runtime substitutions to a path that already ends in `.shp`
- Layer configs containing whitespace-only lines are no longer silently dropped
  from GetCapabilities, which previously made a static vector layer look like it
  needed a hardcoded date to show up
- `default_time` in generated mapfiles is no longer left as a literal `{default}`,
  and no longer carries over from the previously processed layer
- A layer config with no `static` key now defaults to static, matching the
  GetCapabilities service, instead of aborting configuration for the whole endpoint
- `oe2_wmts_configure.py` no longer fails on a `source_mrf` that specifies
  `data_file_path` without `data_file_uri`
- Time service cluster key scans now work with valkey-py, and the fallback
  scans all primaries
- Time service database errors during snap requests are now returned as a 503
  response
- Renamed a test TIFF to remove a `:` from its filename, which is not allowed on
  some filesystems
- The onearth-capabilities healthcheck always passed: an unquoted `&` sent curl
  to the background, and the URL it checked doesn't exist in that container.
  Each check also left a zombie process behind. The healthcheck now queries
  `/oe-status/gc/gc_service?request=wmtsgetcapabilities`

## [2.10.0] - 2026-08-03

### Added
- Multi-architecture (x86_64/arm64) Docker build support
- SLD 1.3.0 support in `SLDtoColorMap.py`
- Pass-through of opaque ZenJPEG tiles as JPEG
- UAT stress test suite with S3-generated time ranges
- Vector layer and DescribeDomains time-variation tests

### Changed
- Upgraded GDAL to v3.13.0 and MapServer to the latest release
- Bumped Python dependency versions, including Pillow

### Fixed
- Invalid TileMatrixSet is now reported as such even when time is omitted
  from a WMTS request

[Unreleased]: https://github.com/nasa-gibs/onearth/compare/v2.11.0...HEAD
[2.11.0]: https://github.com/nasa-gibs/onearth/compare/v2.10.0...v2.11.0
[2.10.0]: https://github.com/nasa-gibs/onearth/compare/v2.9.9...v2.10.0
