#!/usr/bin/env python3

# Copyright (c) 2002-2026, California Institute of Technology.
# All rights reserved.  Based on Government Sponsored Research under contracts NAS7-1407 and/or NAS7-03001.

import sys
import os
import argparse
import glob
import hashlib
import boto3
from botocore.exceptions import ClientError

toolName = "oe_push_s3_legends.py"
versionNumber = os.environ.get('ONEARTH_VERSION', 'unknown')

def get_md5(file_path):
    """Calculate the MD5 checksum of a file to compare with S3 ETag."""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def push_legends(directory, bucket_name, prefix, force=False, dry_run=False, s3_uri=None, cache_control="max-age=86400, public"):
    """Syncs local SVG and PNG legends to an S3 bucket with correct web headers."""
    
    # Configure boto3 client (support localstack via s3_uri if provided)
    if s3_uri:
        s3 = boto3.client('s3', endpoint_url=s3_uri)
    else:
        s3 = boto3.client('s3')

    # Find all generated SVG and PNG files
    search_patterns = [os.path.join(directory, '*.png'), os.path.join(directory, '*.svg')]
    files_to_upload = []
    for pattern in search_patterns:
        files_to_upload.extend(glob.glob(pattern))

    if not files_to_upload:
        print(f"No .png or .svg files found in directory: {directory}")
        return

    print(f"Found {len(files_to_upload)} legend files. Syncing to s3://{bucket_name}/{prefix}...")
    
    uploaded_count = 0
    skipped_count = 0

    for file_path in files_to_upload:
        file_name = os.path.basename(file_path)
        s3_key = os.path.join(prefix, file_name).replace('\\', '/')
        
        # Determine content type for web browsers
        content_type = 'image/png' if file_name.lower().endswith('.png') else 'image/svg+xml'
        local_md5 = get_md5(file_path)

        # Check if file exists and matches on S3 (unless forcing upload)
        if not force:
            try:
                response = s3.head_object(Bucket=bucket_name, Key=s3_key)
                s3_etag = response['ETag'].strip('"')
                
                if local_md5 == s3_etag:
                    print(f"Skipping {file_name} (Unchanged)")
                    skipped_count += 1
                    continue
            except ClientError as e:
                # 404 Not Found means the file is new, which is expected
                if e.response['Error']['Code'] != '404':
                    print(f"Warning: Error checking {file_name} on S3: {e}")
        
        # Upload process
        print(f"Uploading {file_name} -> s3://{bucket_name}/{s3_key}")
        if not dry_run:
            s3.upload_file(
                Filename=file_path,
                Bucket=bucket_name,
                Key=s3_key,
                ExtraArgs={
                    'ContentType': content_type,
                    'CacheControl': cache_control
                }
            )
        uploaded_count += 1

    print("\nSync Complete!")
    print(f"Uploaded: {uploaded_count} | Skipped: {skipped_count}")


def main():
    print(f"{toolName} {versionNumber}\n")
    
    parser = argparse.ArgumentParser(description="Synchronizes locally generated OnEarth legends to an S3 bucket with correct web headers.")
    parser.add_argument('-b', '--bucket', required=True, help="Destination S3 bucket name")
    parser.add_argument('-d', '--dir', required=True, help="Local directory containing the generated legends")
    parser.add_argument('-p', '--prefix', default="legends/", help="S3 prefix (folder path) to upload to (default: 'legends/')")
    parser.add_argument('-f', '--force', action='store_true', help="Force update even if file exists and checksums match")
    parser.add_argument('-n', '--dry-run', action='store_true', help="Perform a trial run with no files actually uploaded")
    parser.add_argument('-s', '--s3_uri', help="S3 URI -- for use with localstack testing")
    parser.add_argument('--cache-control', default="max-age=86400, public", help="Cache-Control header string (default: 'max-age=86400, public')")

    args = parser.parse_args()

    if not os.path.isdir(args.dir):
        print(f"Error: Directory '{args.dir}' does not exist.")
        sys.exit(1)

    # Ensure prefix ends with a slash if not empty
    prefix = args.prefix
    if prefix and not prefix.endswith('/'):
        prefix += '/'

    push_legends(args.dir, args.bucket, prefix, args.force, args.dry_run, args.s3_uri, args.cache_control)

if __name__ == '__main__':
    main()
