# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Release notes for versions prior to 2.10.0 are available on the
[GitHub Releases](https://github.com/nasa-gibs/onearth/releases) page.

## [Unreleased]

## [2.11.0] - 2026-10-13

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
- Bumped urllib3 to 2.8.0, cairosvg to 2.9.1, and updated drifted package pins in the
  onearth-tools image

### Fixed
- Reprojecting paletted PNGs no longer produces unexpectedly opaque tiles
- Patched MapServer to fix a `wms.cgi` segfault when fcgid recycles a process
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
