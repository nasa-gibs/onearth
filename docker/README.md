# Building and Deploying OE2

## Docker Setup

OnEarth uses Docker images for its services. The main OnEarth Docker image "tile-services"
contains WMTS/TWMS tile services and is configured with several
test layers. It requires "capabilities" and "time-services", which are separate Docker images in order to support time dynamic layers. Reprojection and WMS services are also available as separate Docker images.

To build the Docker images and deploy the OnEarth stack,
Update the `ONEARTH_VERSION` and `ONEARTH_RELEASE` variables in `version.sh`
and source the file: `source docker/set_env_vars_docker_compose.sh`.

To build the OnEarth Docker images, `cd docker` and run `docker compose up -d` 
You can override certain environment variables by running: `USE_SSL=false SERVER_NAME=different_server docker compose up -d`
You can also choose to build the OnEarth tools image with the container running with `START_ONEARTH_TOOLS_CONTAINER=1 docker compose --profile enable-tools up -d`

If you would rather use scripts, you can follow this approach: 
Update the `ONEARTH_VERSION` and `ONEARTH_RELEASE` variables in `version.sh`
and source the file: `source version.sh`.
The "deps" Docker image OnEarth dependencies must first be built before the other Docker images. Run `./ci/build_deps_image.sh nasagibs/onearth-deps:$ONEARTH_VERSION` to build the image. It can take a while to build the first time, but rebuilds are not needed unless there is a version or dependency change.

Run: `build.sh` and `run.sh` from the source root.

Alternatively, you can run each Docker image individually by building the
image: `docker build -t onearth .`, and then starting a container using
that image. Make sure to expose the appropriate ports (e.g., port 80) on the
container to access the image server.

By default, the containers use a Docker network `oe2` to communicate with each other.

### CPU Architectures

The Dockerfiles support both `linux/amd64` (x86-64) and `linux/arm64` (aarch64, e.g. AWS Graviton or Apple Silicon).
Images are built for the host architecture by default. To target a different platform (for example, to build
`amd64` images on an Apple Silicon machine), set `DOCKER_PLATFORM` before running the build scripts or
sourcing `set_env_vars_docker_compose.sh`:

```bash
DOCKER_PLATFORM=linux/amd64 ./ci/build_deps_image.sh nasagibs/onearth-deps:$ONEARTH_VERSION
DOCKER_PLATFORM=linux/amd64 ./build.sh
```

Cross-platform builds require QEMU emulation (`docker run --privileged --rm tonistiigi/binfmt --install all`)
and are considerably slower than native builds.

## Configuration Options

OnEarth Docker containers accept the following environment variables. Use the `--env`, `-e` or `--env-file` options when starting the container with Docker. Amazon ECS also supports environment variables.

### onearth-capabilities
* S3_URL: HTTP URL to the public S3 bucket containing MRFs
    (e.g., http://gitc-test-imagery.s3.amazonaws.com)
* REDIS_HOST: Redis endpoint URL
    (e.g., gitc.0001.use1.cache.amazonaws.com)
* DEBUG_LOGGING: `true/false` (defaults `false`) whether to use DEBUG level logging for Apache HTTPD
* S3_CONFIGS: S3 bucket name used for configuration files (e.g., gitc-onearth-configs)
* SERVER_STATUS: `true/false` (defaults `false`) whether to enable the [mod_status](https://httpd.apache.org/docs/2.4/mod/mod_status.html) Apache server status page for this service (/server-status)
* HealthCheck: http://localhost/oe-status/gc/gc_service?request=wmtsgetcapabilities

### onearth-reproject
* DEBUG_LOGGING: `true/false` (defaults `false`) whether to use DEBUG level logging for Apache HTTPD
* S3_CONFIGS: S3 bucket name used for configuration files (e.g., gitc-onearth-configs)
* SERVER_STATUS: `true/false` (defaults `false`) whether to enable the [mod_status](https://httpd.apache.org/docs/2.4/mod/mod_status.html) Apache server status page for this service (/server-status)
* HealthCheck: http://localhost/oe-status_reproject/Raster_Status/default/2004-08-01/GoogleMapsCompatible_Level3/0/0/0.jpeg

### onearth-tile-services
* S3_URL: HTTP URL to the public S3 bucket containing MRFs
    (e.g., http://gitc-test-imagery.s3.amazonaws.com)
* REDIS_HOST: Redis endpoint URL
    (e.g., gitc.0001.use1.cache.amazonaws.com)
* IDX_SYNC: `true/false` (defaults `false`) whether to sync IDX files on local disk at startup with those found in the S3 URL
* DEBUG_LOGGING: `true/false` (defaults `false`) whether to use DEBUG level logging for Apache HTTPD
* S3_CONFIGS: S3 bucket name used for configuration files (e.g., gitc-onearth-configs)
* GENERATE_COLORMAP_HTML: `true/false` (defaults `false`) whether to generate HTML versions of the XML colormaps and place them in `/etc/onearth/colormaps/v1.0/output` and `/etc/onearth/colormaps/v1.3/output`. Useful when these colormaps aren't already stored at `$S3_CONFIGS/colormaps/v1.0/output/` and `$S3_CONFIGS/colormaps/v1.3/output/`, respectively, as OnEarth will first attempt to sync them down from these locations.
* SERVER_STATUS: `true/false` (defaults `false`) whether to enable the [mod_status](https://httpd.apache.org/docs/2.4/mod/mod_status.html) Apache server status page for this service (/server-status)
* HealthCheck: http://localhost/oe-status/Raster_Status/default/2004-08-01/16km/0/0/0.jpeg

### onearth-time-service
* S3_URL: HTTP URL to the public S3 bucket containing MRFs
    (e.g., http://gitc-test-imagery.s3.amazonaws.com)
* REDIS_HOST: Redis endpoint URL
    (e.g., gitc.0001.use1.cache.amazonaws.com)
* DEBUG_LOGGING: `true/false` (defaults `false`) whether to use DEBUG level logging for Apache HTTPD
* HealthCheck: http://localhost/oe2-time-service-proxy-onearth-time-service/

### onearth-wms
* S3_CONFIGS: S3 bucket name used for configuration files (e.g., gitc-onearth-configs)
* SHAPEFILE_BUCKET: Public S3 bucket containing shapefiles. When not specified, OnEarth will be configured to attempt to read shapfiles from `/onearth/shapefiles/` for each WMS request.
* SHAPEFILE_SYNC: `true/false` (defaults `false`) whether to sync shapefiles on local disk at `/onearth/shapefiles/` at startup with those found in the `SHAPEFILE_BUCKET` S3 URL
* USE_LOCAL_SHAPEFILES: `true/false` (defaults `false`) whether to configure OnEarth to load shapefiles from `SHAPEFILE_BUCKET` (when `false`) or from `/onearth/shapefiles/` (when `true`) for WMS requests. Use of local files is generally much faster than reading from S3. Ignored when `SHAPEFILE_BUCKET` isn't specified.
* ENDPOINT_REFRESH: Interval for refreshing the WMS endpoints in minutes
* SERVER_STATUS: `true/false` (defaults `false`) whether to enable the [mod_status](https://httpd.apache.org/docs/2.4/mod/mod_status.html) Apache server status page for this service (/server-status)
* MS_DEBUGLEVEL: MapServer debug level `0`-`5` (defaults `0`). Applied to the `Debug` line of every mapfile header in `/etc/onearth/config/mapserver/` and passed to mapserv.fcgi processes; invalid values fall back to `0`
* CPL_DEBUG: `ON/OFF` (defaults `OFF`) GDAL debug output, passed to mapserv.fcgi processes and applied to `CONFIG "CPL_DEBUG"` lines in mapfile headers (inserted when a header has none, so GDAL answers the lookup from its option table instead of `getenv()`, which crashes wms.cgi at process exit); invalid values fall back to `OFF`
* PROJ_DEBUG: `ON/OFF` (defaults `OFF`) PROJ debug output, passed to mapserv.fcgi processes and applied to `CONFIG "PROJ_DEBUG"` lines in mapfile headers; invalid values fall back to `OFF`
* CORE_DUMPS: `ON/OFF` (defaults `OFF`) core dumps for httpd and the wms.cgi processes it spawns; `OFF` sets the core size limit (soft and hard) to 0 before Apache starts so a crashing process leaves no core on the host
* HealthCheck: http://localhost/wms/oe-status_reproject/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image/jpeg&TRANSPARENT=true&LAYERS=Raster_Status,Vector_Status&CRS=EPSG:3857&STYLES=&WIDTH=256&HEIGHT=256&BBOX=-20037508.34,-20037508.34,20037508.34,20037508.34

See [OnEarth Configuration](../doc/configuration.md) for more information.

### Production disk usage (EC2)

WMS logs stay on the container's local disk under `/var/log`, and rotation keeps them bounded. The MapServer error log and `/var/log/cron_jobs.log` rotate hourly, or within 10 minutes once they pass 100M, and 5 rotated files of each are kept. MapServer, GDAL and PROJ debug output is off by default (see `MS_DEBUGLEVEL`, `CPL_DEBUG` and `PROJ_DEBUG`). The Apache logs under `/var/log/httpd` rotate hourly with `copytruncate` (no `httpd -k graceful`, which left old httpd children holding deleted logs open and retired every wms.cgi at once). A cron job deletes files in `/tmp` older than 60 minutes, and another removes mod_fcgid socket files under `/etc/httpd/run/fcgidsock` that no process has bound any more. Raster layers are generated with `PROCESSING "CLOSE_CONNECTION=NORMAL"` so GDAL_WMS datasets are closed after each request instead of being kept until process exit.

Mount `/run/httpd` as tmpfs. It is the target of `/etc/httpd/run`, where Apache keeps its pid file and the mod_fcgid sockets, so on tmpfs those files never land on the host root disk. `mode=1777` is required. Without it, the tmpfs is created as `root:root` with the image's `710` mode, and Apache, which runs as `www-data`, can't write its pid file and won't start. Note that mode=1777 (world-writable with the sticky bit, like /tmp) is used instead of uid=/gid= mount options on purpose. The image runs every process as www-data (USER www-data in the Dockerfile), so there is no other unprivileged user to lock out, and root ignores mode bits anyway. Don't put the Unix sockets on EFS/NFS: a Unix domain socket is local-kernel IPC and the path is only a name, so there is nothing to share, `bind()` on a network filesystem often fails with `EOPNOTSUPP`, and if it succeeds the stale socket files of one host collide with another host's.

```sh
docker run --tmpfs /run/httpd:size=16m,mode=1777 \
  --log-driver=json-file --log-opt max-size=50m --log-opt max-file=3 \
  nasagibs/onearth-wms:latest
```

For ECS:

```hcl
linuxParameters = {
  tmpfs = [{
    containerPath = "/run/httpd"
    size          = 16 # MiB
    mountOptions  = ["mode=1777"]
  }]
}
```

Production uses the `awslogs` driver, so container stdout/stderr is sent to CloudWatch rather than written to the host disk. Docker run users should set `--log-opt max-size=50m --log-opt max-file=3` or use `awslogs`.

### Test Layers

`localhost/mrf_endpoint/static_test/default/tms/{level}/{row}/{col}.jpg` --
Tests functionality of mod_mrf. Layer is a static layer without a TIME
dimension.

`localhost/mrf_endpoint/date_test/default/{time}/tms/{level}/{row}/{col}.jpg` --
Same as previous, except this layer exists with the period
2015-01-01/2017-01-01/P1Y. Default date is 2015-01-01

`localhost/reproject_endpoint/static_test/default/tms/{level}/{row}/{col}.jpg`
-- Tests functionality of mod_reproject, reprojecting the static layer served by
mod_mrf.

`localhost/reproject_endpoint/date_test/default/{time}/tms/{level}/{row}/{col}.jpg`
-- Same as previous, with a TIME dimension.

If the Time Service is running, it will be available at `localhost/time_service/time?`

## Notes

The Time Service also determines the filenames mod_mrf will look for
when trying to find data for a specific date or time. Currently, it formats them as
`{layer}-{%Y%j%H%M%S}.(idx|pjg)` but may be configured differently.
