# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Release notes for versions prior to 2.10.0 are available on the
[GitHub Releases](https://github.com/nasa-gibs/onearth/releases) page.

## [2.11.2]

### Changed
- AlmaLinux upgrade to 10.3 and httpd/ mod_ssl upgrade to 2.4.63-20.el10_3.1
- Upgraded `valkey-compat-redis` to 8.1.13 in onearth-tools and deps 
- Upgraded openssl-devel to 3.5.10 and go to 1.27.5

## [2.11.1]

### Added
- `SLDtoColorMap.py` now parses SLD 1.0.0 documents whose elements use a
  namespace prefix (e.g. `sld:NamedLayer`), not just the default namespace

### Changed
- Bumped Go to 1.27.5, supercronic to 0.2.52, and pip to 26.3
- Upgraded `openssl-devel` to 3.5.10 and `valkey-compat-redis` to 8.1.12 in
  onearth-deps
- The demo image no longer installs weak dependencies of httpd, mod_ssl and
  perl (`--setopt=install_weak_deps=False`)
- mod_fcgid `FcgidSpawnScoreUpLimit` is raised from its default of 10 to 40 in
  the WMS container, so more wms.cgi processes can be spawned under load
- Upgraded `libcurl-devel` in onearth-deps to `8.12.1-9.el10_3`
- mrfgen now calls `gdal.DontUseExceptions()` at import and checks
  `gdal.Open()` results for `None`
- The time service now writes its Python logs to
  `/var/log/onearth/time_service.log` (tailed to the container output and
  rotated hourly) instead of stderr, which mod_wsgi logged to the Apache error
  log as `[wsgi:error]` regardless of level. Log lines are now formatted as
  `[timestamp] [logger:LEVEL] [pid:tid] message`

## [2.11.0] - 2026-12-01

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

### Changed
- Replaced Redis with Valkey packages and Python client libraries
- The onearth-tools and onearth-test containers now run as the non-root
  `www-data` user, matching the service images
- Removed the `requirements.txt` pip install from the WMS Dockerfile
- mrfgen and vectorgen (`oe_json_to_uvtile.py`) no longer depend on Pillow;
  alpha compositing and PNG output now use NumPy and GDAL
- Bumped urllib3 to 2.8.0, cairosvg to 2.9.1, Pillow to 13.0.0, setuptools to
  84.2.1, rasterio to 1.4.4, valkey-compat-redis to 8.1.10, Go to 1.27.2, and
  supercronic to 0.2.51, and updated drifted package pins in the onearth-tools
  image
- Updated the onearth-deps and onearth-tools package pins to the versions the
  AlmaLinux 10 repos now carry: lua-devel 5.4.8, python3-devel 3.12.16 and
  valkey-compat-redis 8.1.10 in both, plus mod_ssl 2.4.63-13.el10_2.8 and
  openssl-devel 3.5.9 in onearth-deps (whose duplicate `openssl-devel` entry
  was also removed). The patched httpd is now rebuilt from the
  `httpd-2.4.63-13.el10_2.8` source RPM instead of the older `httpd-2.4.63-13.el10_2.4`.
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
- mod_fcgid `FcgidMaxRequestsPerProcess` is raised from 50 to 100 in the WMS
  container, so each wms.cgi process serves twice as many requests before it
  is recycled
- htcacheclean in the time service and capabilities containers now runs every
  30 minutes, removes empty cache directories, and limits the cache by inode
  count (200000) as well as size (64M for the time service, 512M for
  capabilities). Small cache entries each take a full disk block, so the size
  limit alone did not bound disk usage

### Fixed
- The time service's htcacheclean was pointed at `/tmp` instead of the cache
  root `/tmp/apache`, and the capabilities container did not run htcacheclean
  at all, so neither container's Apache disk cache was being cleaned
- The onearth-deps and onearth-tools images failed to build because several
  pinned package versions had been removed from the AlmaLinux 10 repos
- Reprojecting paletted PNGs no longer produces unexpectedly opaque tiles
- `mod_wmts_wrapper` and `mod_convert` only strip a real time-service-appended
  date (`YYYYDDDhhmmss`) from the filename when computing
  `Layer-Identifier-Actual`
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

## [2.10.2] - 2026-11-11

### Changed
- mod_fcgid `FcgidTerminationScore` is set to 0 in the WMS container, so
  exiting wms.cgi processes no longer count against the spawn score. This
  raises the ceiling on how many processes can be started per minute for each
  endpoint

### Removed
- OpenSSH packages from all Docker images; they aren't needed at runtime

## [2.10.1] - 2026-11-09

### Added
- `MS_DEBUGLEVEL`, `CPL_DEBUG` and `PROJ_DEBUG` environment variables for the
  onearth-wms container. They are applied to the mapfile headers and passed to
  mapserv.fcgi processes, and invalid values fall back to the defaults (`0`/`OFF`).
  `CONFIG "CPL_DEBUG"` and `CONFIG "PROJ_DEBUG"` lines are added to mapfile
  headers that don't have them
- `CORE_DUMPS` environment variable for the onearth-wms container (`ON`/`OFF`,
  defaults to `OFF`). When `OFF`, core dumps are disabled for httpd and the
  wms.cgi processes it spawns, so a crashing process doesn't leave a large core
  file on the host
- `oe_sync_s3_configs.py` now syncs `.brn` files
- Documentation on WMS container disk usage in production, including tmpfs and
  log driver settings

### Changed
- Reduced disk and inode usage in the WMS container:
  - MapServer, GDAL and PROJ debug output is now off by default in the sample
    and oe-status mapfile headers
  - The MapServer error log and `cron_jobs.log` now rotate hourly, and also
    whenever they grow past 100M (checked every 10 minutes)
  - Apache logs under `/var/log/httpd` rotate hourly with `copytruncate`
    instead of `httpd -k graceful`. The graceful restart left old httpd
    children holding deleted logs open, so their disk space was never freed,
    and it retired every wms.cgi process at once
  - Files in `/tmp` older than 60 minutes are cleaned up
  - `FcgidProcessLifetime` is set to 1800 seconds
  - Stale mod_fcgid sockets are removed on startup, and a cron job
    (`oe2_fcgid_sock_sweep.sh`) removes sockets that no process has bound any
    more every 10 minutes
  - Raster layers are generated with `PROCESSING "CLOSE_CONNECTION=NORMAL"`,
    so GDAL_WMS datasets are closed after each request instead of being held
    until the wms.cgi process exits
  - docker-compose mounts `/run/httpd` as tmpfs and caps json-file log sizes
- WMS container restarts no longer duplicate cron entries, and `cron_jobs.log`
  is now appended to instead of overwritten
- The time service now reads all layers with pipelined requests in batches of
  500, and scans for layer keys 1000 at a time, so far fewer round trips are
  made to Redis

### Fixed
- Patched MapServer to fix a `wms.cgi` segfault when fcgid recycles a process
- `wms.cgi` no longer segfaults at process exit when GDAL looks up a debug
  option in the freed FastCGI environment
- Layers served through `mod_convert` now return the `Layer-Identifier-Request`, `Layer-Identifier-Actual`,
  `Layer-Time-Request` and `Layer-Time-Actual` response headers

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

[2.11.1]: https://github.com/nasa-gibs/onearth/compare/v2.11.0...HEAD
[2.11.0]: https://github.com/nasa-gibs/onearth/compare/2.10.2...v2.11.0
[2.10.2]: https://github.com/nasa-gibs/onearth/compare/v2.10.1...2.10.2
[2.10.1]: https://github.com/nasa-gibs/onearth/compare/v2.10.0...v2.10.1
[2.10.0]: https://github.com/nasa-gibs/onearth/compare/v2.9.9...v2.10.0
