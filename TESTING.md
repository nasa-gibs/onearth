# OnEarth Testing

## Introduction

This document provides an overview of the testing architecture for OnEarth. It
encompasses continuous testing concepts such as testing across the software
development lifecycle as well as automated execution of tests through
automation.

---

## Testing Categories

- [x] **Unit / Integration Tests:** validate OnEarth modules, services, and
      tools end-to-end inside the test container
- [x] **Static Code Analysis:** pre-commit hooks check syntax, hygiene, and
      secrets before code is committed
- [x] **Security Tests:** secrets detection and container vulnerability
      scanning
- [x] **Build Tests:** verify all OnEarth Docker images build successfully

### Unit / Integration Tests

- Location: `src/test/`
- Purpose: Validate all major OnEarth functionality — Apache modules (mod_mrf,
  mod_wmts_wrapper, mod_twms, etc.), services (time, GetCapabilities, WMS),
  and data tools (mrfgen, vectorgen, colormaps) — against sample data in a
  complete Apache/Redis/MapServer stack.
- Running Tests:
  - Manually (in Docker, recommended):
    1. Build the test image: `./ci/build_test_image.sh <tag_name>`
    2. Run a suite: `./ci/run_test_in_docker.sh nasagibs/onearth-test:latest <test_file.py>`
    3. Results are printed to the console; failing assertions identify the
       specific request/response mismatch
  - Manually (locally):
    1. `pip3 install -r requirements.txt`
    2. `python3 src/test/test_<module>.py`
  - Automatically:
    - Frequency: run the relevant suites before submitting a pull request;
      suites are also exercised in the GIBS internal CI pipeline
    - Results Location: console output / CI job logs
- Contributing:
  - Framework Used: Python `unittest`
  - Tips:
    - Add tests for any new layer configuration options, request parameters,
      or output formats you introduce
    - Test data lives alongside the suites in `src/test/*_test_data/`
    - Expected-output image comparisons use hashes — see existing suites such
      as `src/test/test_mod_wmts_wrapper.py` for the pattern

### Static Code Analysis

- Location: `.pre-commit-config.yaml`
- Purpose: Catch syntax errors, file hygiene issues, and accidentally
  committed secrets before they enter version control.
- Running Tests:
  - Manually:
    1. `pip install pre-commit && pre-commit install`
    2. `pre-commit run --all-files`
  - Automatically:
    - Frequency: on every `git commit` once hooks are installed
    - Results Location: console output at commit time
- Contributing:
  - Framework Used: [pre-commit](https://pre-commit.com)
  - Tips: see `.pre-commit-config.yaml` for the active hooks

### Security Tests

- Location: `.pre-commit-config.yaml` (detect-secrets), `.github/workflows/`
- Purpose: Prevent credentials from entering the repository and detect
  vulnerable dependencies in the OnEarth container images.
- Running Tests:
  - Manually:
    1. Secrets scan: `detect-secrets scan --baseline .secrets.baseline`
    2. Container scan: `grype nasagibs/onearth-tile-services:latest`
  - Automatically:
    - Frequency: secrets checks run on every commit (pre-commit) and every
      push (GitHub Actions)
    - Results Location: console output / GitHub Actions job logs
- Contributing:
  - Framework Used: [detect-secrets](https://github.com/Yelp/detect-secrets),
    [Grype](https://github.com/anchore/grype)
  - Tips: if detect-secrets flags a false positive, audit it with
    `detect-secrets audit .secrets.baseline` rather than bypassing the hook

### Build Tests

- Location: `build.sh`, `docker/`
- Purpose: Verify that all OnEarth container images (tile services, time
  service, capabilities, reproject, WMS, demo, tools) build successfully.
- Running Tests:
  - Manually:
    1. `./build.sh`
    2. Verify images with `docker images | grep onearth`
  - Automatically:
    - Frequency: on release preparation and in the GIBS internal CI pipeline
    - Results Location: console output / CI job logs
- Contributing:
  - Framework Used: Docker
  - Tips: keep dependency versions pinned in the Dockerfiles and
    `requirements.txt`
