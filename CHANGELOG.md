# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Release notes for versions prior to 2.10.0 are available on the
[GitHub Releases](https://github.com/nasa-gibs/onearth/releases) page.

## [Unreleased]

## [2.10.0] - 2026-08-03

### Added
- Multi-architecture (x86_64/arm64) Docker build support
- SLD 1.3.0 support in `SLDtoColorMap.py` (GITC-6468)
- Pass-through of opaque ZenJPEG tiles as JPEG (GITC-8805)
- UAT stress test suite with S3-generated time ranges
- Vector layer and DescribeDomains time-variation tests

### Changed
- Upgraded GDAL to v3.13.0 and MapServer to the latest release (GITC-7464)
- Bumped Python dependency versions, including Pillow (GITC-7464)

### Fixed
- Invalid TileMatrixSet is now reported as such even when time is omitted
  from a WMTS request (GITC-6832)

[Unreleased]: https://github.com/nasa-gibs/onearth/compare/v2.10.0...HEAD
[2.10.0]: https://github.com/nasa-gibs/onearth/compare/v2.9.9...v2.10.0
