## OnEarth Scripts

A set of helper scripts for OnEarth.

## oe_generate_legend.py

This tool generates a color legend image from a GIBS color map XML file.

```
Usage: oe_generate_legend.py --colormap [file] --output [file]

Options:
  --version             show program's version number and exit
  -h, --help            show this help message and exit
  -c COLORMAP, --colormap=COLORMAP
                        Full path or URL of colormap filename.
  -f FORMAT, --format=FORMAT
                        Format of output file. Supported formats: eps, pdf,
                        pgf, png, ps, raw, rgba, svg, svgz. Comma-separated
                        list supported (default: svg,png).
  -o OUTPUT, --output=OUTPUT
                        The full path of the output file (vertical outputs 
                        automatically receive a _V suffix)
  -r ORIENTATION, --orientation=ORIENTATION
                        Orientation of the legend: horizontal, vertical,
                        or both (default)
  -v, --verbose         Print out detailed log messages

```

### Examples:

Generate sample legend in default formats (SVG and PNG) and both orientations (Horizontal and Vertical `_V`):

```
oe_generate_legend.py -c onearth/src/colormaps/samples/ColorMap_v1.2_Sample.xml -o sample.svg

```

Generate horizontal PNG legend with discrete values:

```
oe_generate_legend.py -c onearth/src/colormaps/samples/SampleColorMap_v1.2_Discrete.xml -r horizontal -f png -o sample_discrete.png 

```

Generate horizontal PNG legend with discrete values and white text with black stroke:

```
oe_generate_legend.py -c onearth/src/colormaps/samples/SampleColorMap_v1.2_Discrete.xml -r horizontal -f png -l white -s black -o sample_discrete.png 

```

Generate vertical SVG (including tooltips) legend with continuous values:

```
oe_generate_legend.py -c onearth/src/colormaps/samples/SampleColorMap_v1.2_ContinuousLinear.xml -r vertical -f svg -o sample_continuous.svg

```

Generate horizontal PNG legend with continuous values and classifications verbosely:

```
oe_generate_legend.py -c onearth/src/colormaps/samples/SampleColorMap_v1.2_ContinuousAndClass.xml -r horizontal -f png -v -o sample_continuousclass.png

```

**For more color maps and the GIBS color map schema, checkout [colormaps](https://www.google.com/search?q=../colormaps/).**


## oe_push_s3_legends.py

Synchronizes locally generated OnEarth legends (SVG/PNG) to an S3 bucket. 
Unlike the pull scripts, this pushes data to S3. It calculates MD5 checksums to only upload modified files, and automatically injects the proper `ContentType` and `CacheControl` HTTP headers so web clients render the images inline instead of downloading them.

```text
Usage: oe_push_s3_legends.py [-h] [-b BUCKET] [-d DIR] [-f] [-n] [-p PREFIX]
                             [-s S3_URI] [--cache-control CACHE_CONTROL]

optional arguments:
  -h, --help            show this help message and exit
  -b BUCKET, --bucket BUCKET
                        Destination S3 bucket name
  -d DIR, --dir DIR     Local directory containing the generated legends
  -f, --force           Force update even if file exists and checksums match
  -n, --dry-run         Perform a trial run with no files actually uploaded
  -p PREFIX, --prefix PREFIX
                        S3 prefix (folder path) to upload to (default: 'legends/')
  -s S3_URI, --s3_uri S3_URI
                        S3 URI -- for use with localstack testing
  --cache-control CACHE_CONTROL
                        Cache-Control header string (default: 'max-age=86400, public')

## twmsbox2wmts.py

Converts TWMS bounding box to WMTS tile.  Assumes EPSG:4326 projection.

```
Usage: twmsbox2wmts.py --bbox [bbox]

Options:
  --version             show program's version number and exit
  -h, --help            show this help message and exit
  -b REQUEST_BBOX, --bbox=REQUEST_BBOX
                        The requested TWMS bounding box to be translated
                        (e.g., "-81,36,-72,45").
  -e, --epsg            The EPSG code for projection.
                        Supports EPSG:4326 (default), EPSG:3857, EPSG:3031, EPSG:3413
  -T, --tilesize        Override the tilesize value decided by the EPSG code

```

## wmts2twmsbox.py

Converts WMTS row and column to equivalent TWMS bounding box.  Assumes EPSG:4326 projection.

```
Usage: wmts2twmsbox.py --col [TILECOL] --row [TILEROW] --scale_denominator [value] OR --top_left_bbox [bbox]

Options:
  --version             show program's version number and exit
  -h, --help            show this help message and exit
  -e, --epsg            The EPSG code for projection.
                        Supports EPSG:4326 (default), EPSG:3857, EPSG:3031, EPSG:3413
  -c COL, --col=COL     WMTS TILECOL value.
  -r ROW, --row=ROW     WMTS TILEROW value.
  -s SCALE_DENOMINATOR, --scale_denominator=SCALE_DENOMINATOR
                        WMTS scale denominator value from getCapabilities.
  -t TOP_LEFT_BBOX, --top_left_bbox=TOP_LEFT_BBOX
                        The TWMS bounding box for the top-left corner tile
                        (e.g., "-180,81,-171,90").
  -T, --tilesize        Override the tilesize value decided by the EPSG code

```

## oe_sync_s3_configs.py

This script synchronizes OnEarth config files on S3 with those on a file system.
Files on S3 will always act as the 'master' (i.e., files found on S3 that are not on the file system
will be downloaded, while files found on the file system but not on S3 will be deleted).
File modifications are not detected. Use --force to overwrite existing files.

```
Usage: oe_sync_s3_configs.py [-h] [-b BUCKET] [-d DIR] [-f] [-c] [-n] [-p PREFIX]
                             [-s S3_URI]

Downloads OnEarth layer configurations from S3 bucket contents.

optional arguments:
  -h, --help            show this help message and exit
  -b BUCKET, --bucket BUCKET
                        bucket name
  -d DIR, --dir DIR     Directory on file system to sync
  -f, --force           Force update even if file exists
  -n, --dry-run         Perform a trial run with no changes made
  -p PREFIX, --prefix PREFIX
                        S3 prefix to use
  -s S3_URI, --s3_uri S3_URI
                        S3 URI -- for use with localstack testing

```

## oe_sync_s3_idx.py

This script synchronizes IDX files on S3 with those on a file system.
Files on S3 will always act as the 'master' (i.e., files found on S3 that are not on the file system
will be downloaded, while files found on the file system but not on S3 will be deleted).
File modifications are not detected. Use --force to overwrite existing files. Use --checksum to determine whether
existing files should be overwritten based on a mismatching checksum with S3 object.

```
Usage: oe_sync_s3_idx.py [-h] [-b BUCKET] [-d DIR] [-f] [-n] [-p PREFIX]
                         [-s S3_URI]

Rebuilds IDX files on system from S3 bucket contents.

optional arguments:
  -h, --help            show this help message and exit
  -b BUCKET, --bucket BUCKET
                        bucket name
  -d DIR, --dir DIR     Directory on file system to sync
  -f, --force           Force update even if file exists
  -c, --checksum        Evaluate checksum of local file against s3 object and 
                        update even mismatched
  -n, --dry-run         Perform a trial run with no changes made
  -p PREFIX, --prefix PREFIX
                        S3 prefix to use
  -s S3_URI, --s3_uri S3_URI
                        S3 URI -- for use with localstack testing

```

## image_compare.py

Compares files between two directories. For PNG, JPEG, and TIFF files, it compares pixel differences and creates difference images using Pillow. For CSV files, it compares contents exactly. For SVG files, it compares both the text contents and the rendered image (requires cairosvg for image comparison). For other files, it compares binary contents. Useful for regression testing or validating output changes.

```
Usage: image_compare.py [original_dir] [updated_dir] [--diff-dir DIFF_DIR] [--debug]

Compares files in the updated directory to those in the original directory.

Positional arguments:
  original_dir           Original results directory
  updated_dir            Updated results directory

Optional arguments:
  --diff-dir DIFF_DIR    Directory to save difference images (default: <updated_dir>_diff)
  --debug                Enable debug output for troubleshooting

Behavior:
- For each file in the updated directory, compares it to the file of the same name in the original directory.
- PNG, JPEG, TIFF files: pixel-by-pixel comparison using Pillow. If differences are found, a diff image is saved in the diff directory.
- LERC files (and TIFFs with LERC compression): compared pixel-by-pixel using GDAL and numpy if available; if not, falls back to binary comparison. Diff images are generated for LERC differences if possible.
- SVG files: compared as text, and also rendered to images and compared (requires cairosvg; if not installed, only text comparison is performed).
- CSV and other text files: compared as text.
- All other files: compared as binary.
- If a file cannot be opened as an image, the script falls back to text comparison, then binary comparison.
- Reports identical, different, and missing files, and summarizes the results at the end.

Example:
  python image_compare.py baseline_results/ new_results/ --diff-dir diff_images/ --debug


```

## Contact

Contact us by sending an email to
[earthdata-support@nasa.gov](https://www.google.com/search?q=mailto%3Aearthdata-support%40nasa.gov)
