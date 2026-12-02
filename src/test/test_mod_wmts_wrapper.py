#!/usr/bin/env python3

#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""
Test suite for mod_wmts_wrapper.
"""

import os
import sys
import unittest
import xmlrunner
from oe_test_utils import file_text_replace, restart_apache, test_wmts_error, make_dir_tree, check_tile_request, redis_running, seed_redis_data, seed_redis_best_data, remove_redis_layer, bulk_replace, check_response_code, get_url, check_layer_headers
from optparse import OptionParser
import shutil
from subprocess import Popen, PIPE
import valkey
import requests
import time
import png

base_url = 'http://localhost'
apache_conf_dir = '/etc/httpd/conf.d'

# Add the time service module to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'modules', 'time_service'))
from time_service import OnearthTimeService

BASE_APACHE_TEMPLATE = """<IfModule !mrf_module>
   LoadModule mrf_module modules/mod_mrf.so
</IfModule>

<IfModule !receive_module>
    LoadModule receive_module modules/mod_receive.so
</IfModule>

<IfModule !retile_module>
    LoadModule retile_module modules/mod_retile.so
</IfModule>

<IfModule !brunsli_module>
    LoadModule brunsli_module modules/mod_brunsli.so
</IfModule>

<IfModule !wmts_wrapper_module>
    LoadModule wmts_wrapper_module modules/mod_wmts_wrapper.so
</IfModule>

<IfModule !convert_module>
        LoadModule convert_module modules/mod_convert.so
</IfModule>

<Directory /build/test/ci_tests/tmp>
 Require all granted
</Directory>

Alias /{alias} {endpoint_path}
Alias /{reproj_alias} {reproj_endpoint_path}

<Directory {endpoint_path}>
    WMTSWrapperRole root
</Directory>

<Directory {reproj_endpoint_path}>
    WMTSWrapperRole root
</Directory>
"""

MOD_MRF_NODATE_APACHE_TEMPLATE = """<Directory {endpoint_path}/{layer_name}>
    WMTSWrapperRole layer
    WMTSWrapperMimeType image/jpeg
</Directory>

<Directory {endpoint_path}/{layer_name}/default>
    WMTSWrapperRole style
</Directory>

<Directory {endpoint_path}/{layer_name}/default/{tilematrixset}>
    WMTSWrapperRole tilematrixset
    MRF_ConfigurationFile {config_file_path}
    MRF_RegExp {alias}
</Directory>
"""

MOD_MRF_DATE_APACHE_TEMPLATE = """<Directory {endpoint_path}/{layer_name}>
    WMTSWrapperRole layer
    WMTSWrapperMimeType image/jpeg
</Directory>

<Directory {endpoint_path}/{layer_name}/default>
    WMTSWrapperRole style
    WMTSWrapperEnableTime On
    WMTSWrapperTimeLookupUri /date_service/date_service
</Directory>

<Directory {endpoint_path}/{layer_name}/default/{tilematrixset}>
    WMTSWrapperRole tilematrixset
    WMTSWrapperEnableYearDir {year_dir}
    WMTSWrapperLayerAlias {layer_name}
    MRF_ConfigurationFile {config_file_path}
    MRF_RegExp {layer_name}
</Directory>
"""

# Sub-daily layers organized into YYYY/DDD (year/day-of-year) directories
MOD_MRF_DATE_DAYDIR_APACHE_TEMPLATE = """<Directory {endpoint_path}/{layer_name}>
    WMTSWrapperRole layer
    WMTSWrapperMimeType image/jpeg
</Directory>

<Directory {endpoint_path}/{layer_name}/default>
    WMTSWrapperRole style
    WMTSWrapperEnableTime On
    WMTSWrapperTimeLookupUri /date_service/date_service
</Directory>

<Directory {endpoint_path}/{layer_name}/default/{tilematrixset}>
    WMTSWrapperRole tilematrixset
    WMTSWrapperEnableYearDir On
    WMTSWrapperEnableDayDir On
    WMTSWrapperLayerAlias {layer_name}
    MRF_ConfigurationFile {config_file_path}
    MRF_RegExp {layer_name}
</Directory>
"""

MOD_CONVERT_DATE_APACHE_TEMPLATE = """<Directory {endpoint_path}/{layer_name}>
    WMTSWrapperRole layer
    WMTSWrapperMimeType image/png
</Directory>

<Directory {endpoint_path}/{layer_name}/default>
    WMTSWrapperRole style
    WMTSWrapperEnableTime On
    WMTSWrapperTimeLookupUri /date_service/date_service
</Directory>

<Directory {endpoint_path}/{layer_name}/default/{tilematrixset}>
    WMTSWrapperRole tilematrixset
    WMTSWrapperEnableYearDir {year_dir}
    WMTSWrapperLayerAlias {layer_name}
    Convert_ConfigurationFiles {config_files_paths}
    Convert_RegExp {layer_name}
    Convert_Source {convert_source}
</Directory>
"""

MOD_REPROJECT_NODATE_APACHE_TEMPLATE = """<Directory {endpoint_path}/{layer_name}>
    WMTSWrapperRole layer
    WMTSWrapperMimeType image/jpeg
</Directory>

<Directory {endpoint_path}/{layer_name}/default>
    WMTSWrapperRole style
</Directory>

<Directory {endpoint_path}/{layer_name}/default/{tilematrixset}>
    WMTSWrapperRole tilematrixset
    Retile_ConfigurationFiles {src_config} {dest_config}
    Retile_RegExp {layer_name}
    Retile_Source {src_path} {src_postfix}
</Directory>
"""

MOD_REPROJECT_DATE_APACHE_TEMPLATE = """<Directory {endpoint_path}/{layer_name}>
    WMTSWrapperRole layer
    WMTSWrapperMimeType {mime}
</Directory>

<Directory {endpoint_path}/{layer_name}/default>
    WMTSWrapperEnableTime On
    WMTSWrapperTimeLookupUri /date_service/date_service
    WMTSWrapperRole style
</Directory>

<Directory {endpoint_path}/{layer_name}/default/{tilematrixset}>
    WMTSWrapperRole tilematrixset
    Retile_ConfigurationFiles {src_config} {dest_config}
    Retile_RegExp {layer_name}
    Retile_Source {src_path} {src_postfix}
</Directory>
"""

MOD_MRF_PALETTED_NODATE_APACHE_TEMPLATE = """<Directory {endpoint_path}/{layer_name}>
    WMTSWrapperRole layer
    WMTSWrapperMimeType image/png
</Directory>

<Directory {endpoint_path}/{layer_name}/default>
    WMTSWrapperRole style
</Directory>

<Directory {endpoint_path}/{layer_name}/default/{tilematrixset}>
    WMTSWrapperRole tilematrixset
    MRF_ConfigurationFile {config_file_path}
    MRF_RegExp {alias}
</Directory>
"""

MOD_REPROJECT_PALETTED_NODATE_APACHE_TEMPLATE = """<Directory {endpoint_path}/{layer_name}>
    WMTSWrapperRole layer
    WMTSWrapperMimeType image/png
</Directory>

<Directory {endpoint_path}/{layer_name}/default>
    WMTSWrapperRole style
</Directory>

<Directory {endpoint_path}/{layer_name}/default/{tilematrixset}>
    WMTSWrapperRole tilematrixset
    Retile_ConfigurationFiles {src_config} {dest_config}
    Retile_RegExp {layer_name}
    Retile_Source {src_path} .png
</Directory>
"""

# Python time service setup instead of Lua
DATE_SERVICE_APACHE_TEMPLATE = """<IfModule !wsgi_module>
        LoadModule wsgi_module modules/mod_wsgi.so
</IfModule>

WSGIDaemonProcess time_service python-path={config_path}
WSGIScriptAlias /time_service/time {config_path}/wsgi_app_time_service.py
WSGIScriptAlias /oe2-time-service-proxy-onearth-time-service {config_path}/wsgi_app_time_service.py
WSGIScriptAlias /date_service/date_service {config_path}/wsgi_app_time_service.py

<Directory {config_path}>
        WSGIProcessGroup time_service
        WSGIApplicationGroup %{{GLOBAL}}
        Options Indexes FollowSymLinks
        AllowOverride None
        Require all granted
</Directory>
"""

MOD_MRF_CONFIG_TEMPLATE = """Size {size_x} {size_y} 1 {bands}
    PageSize {tile_size_x} {tile_size_y} 1 {bands}
    SkippedLevels {skipped_levels}
    IndexFile {idx_path}
    {data_config}
"""

MOD_CONVERT_CONFIG_TEMPLATE = """Size {size_x} {size_y} 1 {bands}
    PageSize {tile_size_x} {tile_size_y} 1 {bands}
    SkippedLevels {skipped_levels}
    EmptyTile {empty_tile}
"""

MOD_REPROJECT_SRC_CONFIG_TEMPLATE = """Size {size_x} {size_y} 1 {bands}
    PageSize {tile_size_x} {tile_size_y} 1 {bands}
    SkippedLevels {skipped_levels}
    Projection {projection}
    BoundingBox {bbox}
"""

MOD_REPROJECT_DEST_CONFIG_TEMPLATE = """Size {size_x} {size_y} 1 {bands}
    PageSize {tile_size_x} {tile_size_y} 1 {bands}
    Nearest Off
    SkippedLevels {skipped_levels}
    Projection {projection}
    BoundingBox {bbox}
    MimeType {mime}
    Oversample On
    ExtraLevels 3
"""


GEDI_VERSION_LAYER = 'GEDI_ISS_L3_Elevation_Mean_Lowest_Mode_201904-202010_v2_STD'
MODIS_VERSION_LAYER = 'MODIS_Terra_CorrectedReflectance_TrueColor_v6.1_STD'
DATED_VERSION_LAYER = 'test_mrf_date_201904-202010_v2_STD'


class TestModWmtsWrapper(unittest.TestCase):
    @classmethod
    def setUpClass(self):
        self.base_tmp_path = '/build/test/ci_tests/tmp'
        self.endpoint_path = '/build/test/ci_tests/tmp/mod_wmts_wrapper_mrf'
        self.endpoint_prefix_mrf = 'mod_wmts_wrapper_mrf'
        self.reproj_endpoint_path = '/build/test/ci_tests/tmp/mod_wmts_wrapper_reproject'
        self.endpoint_prefix_reproject = 'mod_wmts_wrapper_reproject'
        self.redis_layers = []

        base_apache_config = bulk_replace(
            BASE_APACHE_TEMPLATE,
            [('{endpoint_path}', self.endpoint_path),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{reproj_endpoint_path}', self.reproj_endpoint_path),
             ('{reproj_alias}', self.endpoint_prefix_reproject)])

        self.base_apache_path = os.path.join(
            apache_conf_dir, 'mod_wmts_wrapper_test_base.conf')
        with open(self.base_apache_path, 'w+') as f:
            f.write(base_apache_config)

        self.mrf_prefix = 'test_mrf'

        if not redis_running():
            Popen(['redis-server'])
        time.sleep(2)
        if not redis_running():
            print("WARNING: Can't access Redis server. Tests may fail.")

        self.setup_mrf_nodate()
        self.setup_mrf_date()
        self.setup_mrf_version_layers()
        self.setup_date_service()
        self.setup_mrf_date_yeardir()
        self.setup_mrf_date_daydir()
        self.setup_mrf_reproject_nodate()
        self.setup_mrf_reproject_date()
        self.setup_mrf_reproject_paletted()
        self.setup_brunsli_source_mrf_date_yeardir()
        self.setup_zenjpeg_source_mrf_date_yeardir()
        self.setup_zenjpeg_convert_mrf_date_yeardir()
        restart_apache()

    @classmethod
    def setup_date_service(self):
        # Start redis
        if not redis_running():
            Popen(['redis-server'])
        time.sleep(2)
        if not redis_running():
            print("WARNING: Can't access Redis server. Tests may fail.")

        # Create Python time service instance
        time_service = OnearthTimeService()
        handler_func = time_service.time_service(
            {"handler_type": "redis", "host": "127.0.0.1"},
            {"filename_format": "basic"}
        )
        self.handler = staticmethod(handler_func)

         # Copy Python WSGI config from source file
        test_wsgi_config_dest_path = '/build/test/ci_tests/tmp/time_service_test'
        test_wsgi_config_filename = 'wsgi_app_time_service.py'
        self.test_python_config_location = os.path.join(test_wsgi_config_dest_path,
                                                     test_wsgi_config_filename)

        make_dir_tree(test_wsgi_config_dest_path, ignore_existing=True)

        # Read the actual wsgi_app_time_service.py file from the docker directory
        source_wsgi_path = '/home/oe2/onearth/docker/time_service/wsgi_app_time_service.py'
        with open(source_wsgi_path, 'r') as f:
            wsgi_content = f.read()

        # Replace the placeholder with test value
        wsgi_content = wsgi_content.replace('{REDIS_HOST}', '127.0.0.1')

        # Write to test location
        with open(self.test_python_config_location, 'w+') as f:
            f.write(wsgi_content)

        # Copy Apache config
        self.time_service_test_config_dest_path = os.path.join(
            '/etc/httpd/conf.d', 'oe2_test_date_service.conf')
        with open(self.time_service_test_config_dest_path, 'w+') as dest:
            dest.write(
                DATE_SERVICE_APACHE_TEMPLATE.replace(
                    '{config_path}', test_wsgi_config_dest_path))

        self.time_service_url = 'http://localhost/time_service/time?'

        restart_apache()

        r = requests.get(self.time_service_url)
        if r.status_code != 200:
            print(
                "WARNING: Can't access date service at url: {}. Tests may fail"
            .format(self.time_service_url))

    @classmethod
    def setup_mrf_nodate(self):
        # Configure mod_mrf setup
        size_x = 2560
        size_y = 1280
        tile_size = 512
        image_type = "jpeg"
        tilematrixset = '16km'

        config_prefix = self.mrf_prefix + '_nodate'

        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.mrf_endpoint_path_nodate = os.path.join(self.endpoint_path,
                                                     layer_path)
        self.mrf_url_nodate = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_mrf, config_prefix)

        apache_config = bulk_replace(
            MOD_MRF_NODATE_APACHE_TEMPLATE,
            [('{config_path}', config_prefix),
             ('{config_file_path}',
              os.path.join(self.mrf_endpoint_path_nodate,
                           config_prefix + '.config')),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset),
             ('{tilematrixset}', tilematrixset)])

        self.mod_mrf_apache_config_path_nodate = os.path.join(
            apache_conf_dir, config_prefix + '.conf')
        with open(self.mod_mrf_apache_config_path_nodate, 'w+') as f:
            f.write(apache_config)

        # Copy test imagery
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(self.mrf_endpoint_path_nodate, ignore_existing=True)
        idx_path = os.path.join(self.mrf_endpoint_path_nodate,
                                config_prefix + '.idx')
        data_path = os.path.join(self.mrf_endpoint_path_nodate,
                                 config_prefix + '.pjg')
        shutil.copy(
            os.path.join(test_imagery_path, config_prefix + '.idx'), idx_path)
        shutil.copy(
            os.path.join(test_imagery_path, config_prefix + '.pjg'), data_path)

        # Build layer config
        data_config = 'DataFile ' + data_path
        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{idx_path}', idx_path), ('{data_config}', data_config),
             ('{skipped_levels}', '0' if size_x == size_y else '1')])

        mod_mrf_config_path = os.path.join(self.mrf_endpoint_path_nodate,
                                           config_prefix + '.config')

        with open(mod_mrf_config_path, 'w+') as f:
            f.write(mod_mrf_config)

    @classmethod
    def setup_mrf_date(self):
        # Configure mod_mrf setup
        size_x = 2560
        size_y = 1280
        tile_size = 512
        image_type = "jpeg"
        tilematrixset = '16km'

        config_prefix = 'test_mrf_date'

        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.mrf_endpoint_path_date = os.path.join(self.endpoint_path,
                                                   layer_path)
        self.mrf_url_date = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_mrf, config_prefix)
        apache_config = bulk_replace(
            MOD_MRF_DATE_APACHE_TEMPLATE,
            [('{config_path}', self.mrf_endpoint_path_date),
             ('{config_file_path}',
              os.path.join(self.mrf_endpoint_path_date,
                           config_prefix + '.config')),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset), ('{year_dir}', 'Off')])

        self.mod_mrf_apache_config_path_date = os.path.join(
            apache_conf_dir, config_prefix + '.conf')
        with open(self.mod_mrf_apache_config_path_date, 'w+') as f:
            f.write(apache_config)

        # Copy test imagery
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(self.mrf_endpoint_path_date, ignore_existing=True)

        for date in ['2012001000000', '2015001000000']:
            date_idx_path = os.path.join(self.mrf_endpoint_path_date,
                                         config_prefix + '-' + date + '.idx')
            date_data_path = os.path.join(self.mrf_endpoint_path_date,
                                          config_prefix + '-' + date + '.pjg')
            shutil.copy(
                os.path.join(test_imagery_path,
                             config_prefix + '-' + date + '.idx'),
                date_idx_path)
            shutil.copy(
                os.path.join(test_imagery_path,
                             config_prefix + '-' + date + '.pjg'),
                date_data_path)

        idx_path = os.path.join(self.mrf_endpoint_path_date, '${filename}.idx')
        data_path = os.path.join(self.mrf_endpoint_path_date,
                                 '${filename}.pjg')
        # Build layer config
        data_config = 'DataFile ' + data_path
        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{idx_path}', idx_path), ('{data_config}', data_config),
             ('{skipped_levels}', '0' if size_x == size_y else '1')])

        mod_mrf_config_path = os.path.join(self.mrf_endpoint_path_date,
                                           config_prefix + '.config')

        with open(mod_mrf_config_path, 'w+') as f:
            f.write(mod_mrf_config)

        redis_data = [
            ('test_mrf_date', '2012-01-01', '2012-01-01/2016-01-01/P1Y',
             '2013-06-06', '2013-01-01T00:00:00Z'),
        ]
        seed_redis_data(redis_data)
        self.redis_layers.append(redis_data)

        # Create test "best" data files for test_mod_mrf_best_tile_headers test
        best_filename = 'test_mrf_date-BEST'
        seed_redis_best_data(redis_data, best_filename, db_keys=[])

        date = '2012001000000'
        new_date = '2013001000000'
        shutil.copy(
            os.path.join(test_imagery_path,
                            config_prefix + '-' + date + '.idx'),
            os.path.join(self.mrf_endpoint_path_date,
                            best_filename + '-' + new_date + '.idx'))
        shutil.copy(
            os.path.join(test_imagery_path,
                            config_prefix + '-' + date + '.pjg'),
            os.path.join(self.mrf_endpoint_path_date,
                            best_filename + '-' + new_date + '.pjg'))

    @classmethod
    def setup_mrf_version_layer(self, layer_name, period, default, file_suffix):
        size_x = 2560
        size_y = 1280
        tile_size = 512
        tilematrixset = '16km'
        src_prefix = 'test_mrf_date'
        src_date = '2012001000000'

        endpoint_path = os.path.join(self.endpoint_path, layer_name, 'default', tilematrixset)
        apache_config = bulk_replace(
            MOD_MRF_DATE_APACHE_TEMPLATE,
            [('{config_file_path}', os.path.join(endpoint_path, layer_name + '.config')),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', layer_name),
             ('{tilematrixset}', tilematrixset), ('{year_dir}', 'Off')])

        apache_config_path = os.path.join(apache_conf_dir, layer_name + '.conf')
        with open(apache_config_path, 'w+') as f:
            f.write(apache_config)
        self.mod_mrf_apache_config_paths_version.append(apache_config_path)

        test_imagery_path = os.path.join(os.getcwd(), 'mod_wmts_wrapper_test_data')
        make_dir_tree(endpoint_path, ignore_existing=True)
        for ext in ['.idx', '.pjg']:
            shutil.copy(
                os.path.join(test_imagery_path, src_prefix + '-' + src_date + ext),
                os.path.join(endpoint_path, layer_name + file_suffix + ext))

        mod_mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', 3),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{idx_path}', os.path.join(endpoint_path, '${filename}.idx')),
             ('{data_config}', 'DataFile ' + os.path.join(endpoint_path, '${filename}.pjg')),
             ('{skipped_levels}', '1')])
        with open(os.path.join(endpoint_path, layer_name + '.config'), 'w+') as f:
            f.write(mod_mrf_config)

        redis_data = [(layer_name, default, period)]
        seed_redis_data(redis_data)
        self.redis_layers.append(redis_data)

    @classmethod
    def setup_mrf_version_layers(self):
        # Layers whose identifiers carry version chips, used to check Layer-Identifier-Actual
        self.mod_mrf_apache_config_paths_version = []
        static_period = '1900-01-01/2899-12-31/P1000Y'
        # Static layers: the time service returns the bare layer name as the filename
        self.setup_mrf_version_layer(GEDI_VERSION_LAYER, static_period, '1900-01-01', '')
        self.setup_mrf_version_layer(MODIS_VERSION_LAYER, static_period, '1900-01-01', '')
        # Dated layer: the time service appends '-YYYYDDDhhmmss' to the layer name
        self.setup_mrf_version_layer(DATED_VERSION_LAYER, '2012-01-01/2012-01-01/P1Y', '2012-01-01', '-2012001000000')

    @classmethod
    def setup_mrf_date_yeardir(self):
        # Configure mod_mrf setup
        size_x = 2560
        size_y = 1280
        tile_size = 512
        image_type = "jpeg"
        tilematrixset = '16km'
        year = '2012'

        config_prefix = 'test_mrf_date_yeardir'

        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.mrf_endpoint_path_date_yeardir = os.path.join(
            self.endpoint_path, layer_path)
        self.mrf_url_date = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_mrf, config_prefix)
        apache_config = bulk_replace(
            MOD_MRF_DATE_APACHE_TEMPLATE,
            [('{config_path}', self.mrf_endpoint_path_date_yeardir),
             ('{config_file_path}',
              os.path.join(self.mrf_endpoint_path_date_yeardir,
                           config_prefix + '.config')),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset), ('{year_dir}', 'On')])

        self.mod_mrf_apache_config_path_date_yeardir = os.path.join(
            apache_conf_dir, config_prefix + '.conf')
        with open(self.mod_mrf_apache_config_path_date_yeardir, 'w+') as f:
            f.write(apache_config)

        # Copy test imagery
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(
            self.mrf_endpoint_path_date_yeardir, ignore_existing=True)

        for date in ['2012001000000', '2015001000000']:
            yeardir = os.path.join(self.mrf_endpoint_path_date_yeardir,
                                   date[:4])

            make_dir_tree(yeardir, ignore_existing=True)

            date_idx_path = os.path.join(yeardir,
                                         config_prefix + '-' + date + '.idx')
            date_data_path = os.path.join(yeardir,
                                          config_prefix + '-' + date + '.pjg')
            shutil.copy(
                os.path.join(test_imagery_path,
                             config_prefix + '-' + date + '.idx'),
                date_idx_path)
            shutil.copy(
                os.path.join(test_imagery_path,
                             config_prefix + '-' + date + '.pjg'),
                date_data_path)

        idx_path = os.path.join(self.mrf_endpoint_path_date_yeardir,
                                '${YYYY}/${filename}.idx')
        data_path = os.path.join(self.mrf_endpoint_path_date_yeardir,
                                 '${YYYY}/${filename}.pjg')

        # Build layer config
        data_config = 'DataFile ' + data_path
        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{idx_path}', idx_path), ('{data_config}', data_config),
             ('{skipped_levels}', '0' if size_x == size_y else '1')])

        mod_mrf_config_path = os.path.join(self.mrf_endpoint_path_date_yeardir,
                                           config_prefix + '.config')

        with open(mod_mrf_config_path, 'w+') as f:
            f.write(mod_mrf_config)

        redis_data = [
            ('test_mrf_date_yeardir', '2012-01-01',
             '2012-01-01/2016-01-01/P1Y', '2013-06-06',
             '2013-01-01T00:00:00Z'),
        ]
        seed_redis_data(redis_data)
        self.redis_layers.append(redis_data)
    
    @classmethod
    def setup_mrf_date_daydir(self):
        # Configure mod_mrf setup for a sub-daily layer whose IDX/data files are
        # organized into YYYY/DDD (year/day-of-year) directories.
        size_x = 2560
        size_y = 1280
        tile_size = 512
        image_type = "jpeg"
        tilematrixset = '16km'

        config_prefix = 'test_mrf_date_daydir'
        # Source imagery (byte-identical to the flat test_mrf_date layer, so the
        # served tiles hash to the same known values).
        src_prefix = 'test_mrf_date'

        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.mrf_endpoint_path_date_daydir = os.path.join(
            self.endpoint_path, layer_path)
        self.mrf_url_date = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_mrf, config_prefix)
        apache_config = bulk_replace(
            MOD_MRF_DATE_DAYDIR_APACHE_TEMPLATE,
            [('{config_path}', self.mrf_endpoint_path_date_daydir),
             ('{config_file_path}',
              os.path.join(self.mrf_endpoint_path_date_daydir,
                           config_prefix + '.config')),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset)])

        self.mod_mrf_apache_config_path_date_daydir = os.path.join(
            apache_conf_dir, config_prefix + '.conf')
        with open(self.mod_mrf_apache_config_path_date_daydir, 'w+') as f:
            f.write(apache_config)

        # Copy test imagery into YYYY/DDD subdirectories
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(
            self.mrf_endpoint_path_date_daydir, ignore_existing=True)

        # Both dates are Jan 1, so the day-of-year directory is '001'
        for date in ['2012001000000', '2015001000000']:
            year = date[:4]
            doy = date[4:7]
            daydir = os.path.join(self.mrf_endpoint_path_date_daydir, year, doy)
            make_dir_tree(daydir, ignore_existing=True)

            date_idx_path = os.path.join(daydir,
                                         config_prefix + '-' + date + '.idx')
            date_data_path = os.path.join(daydir,
                                          config_prefix + '-' + date + '.pjg')
            shutil.copy(
                os.path.join(test_imagery_path,
                             src_prefix + '-' + date + '.idx'),
                date_idx_path)
            shutil.copy(
                os.path.join(test_imagery_path,
                             src_prefix + '-' + date + '.pjg'),
                date_data_path)

        idx_path = os.path.join(self.mrf_endpoint_path_date_daydir,
                                '${YYYY}/${DDD}/${filename}.idx')
        data_path = os.path.join(self.mrf_endpoint_path_date_daydir,
                                 '${YYYY}/${DDD}/${filename}.pjg')

        # Build layer config
        data_config = 'DataFile ' + data_path
        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{idx_path}', idx_path), ('{data_config}', data_config),
             ('{skipped_levels}', '0' if size_x == size_y else '1')])

        mod_mrf_config_path = os.path.join(self.mrf_endpoint_path_date_daydir,
                                           config_prefix + '.config')

        with open(mod_mrf_config_path, 'w+') as f:
            f.write(mod_mrf_config)

        redis_data = [
            ('test_mrf_date_daydir', '2012-01-01',
             '2012-01-01/2016-01-01/P1Y', '2013-06-06',
             '2013-01-01T00:00:00Z'),
        ]
        seed_redis_data(redis_data)
        self.redis_layers.append(redis_data)

    @classmethod
    def setup_zenjpeg_source_mrf_date_yeardir(self):
        # Configure mod_mrf setup
        size_x = 20480
        size_y = 10240
        tile_size = 512
        image_type = "jpeg"
        tilematrixset = '2km'
        year = '2012'

        config_prefix = 'test_zenjpeg_convert_mrf_date_yeardir_ZENJPEG'

        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.mrf_zenjpeg_source_endpoint_path_date_yeardir = os.path.join(
            self.endpoint_path, layer_path)
        self.mrf_url_date = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_mrf, config_prefix)
        apache_config = bulk_replace(
            MOD_MRF_DATE_APACHE_TEMPLATE,
            [('{config_path}', self.mrf_zenjpeg_source_endpoint_path_date_yeardir),
             ('{config_file_path}',
              os.path.join(self.mrf_zenjpeg_source_endpoint_path_date_yeardir,
                           config_prefix + '.config')),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset), ('{year_dir}', 'On')])

        self.mod_mrf_zenjpeg_source_apache_config_path_date_yeardir = os.path.join(
            apache_conf_dir, config_prefix + '.conf')
        with open(self.mod_mrf_zenjpeg_source_apache_config_path_date_yeardir, 'w+') as f:
            f.write(apache_config)

        # Copy test imagery
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(
            self.mrf_zenjpeg_source_endpoint_path_date_yeardir, ignore_existing=True)

        date = '2012053000000'
        yeardir = os.path.join(self.mrf_zenjpeg_source_endpoint_path_date_yeardir,
                                date[:4])

        make_dir_tree(yeardir, ignore_existing=True)

        date_idx_path = os.path.join(yeardir,
                                        config_prefix + '-' + date + '.idx')
        date_data_path = os.path.join(yeardir,
                                        config_prefix + '-' + date + '.pjg')
        shutil.copy(
            os.path.join(test_imagery_path,
                            config_prefix + '-' + date + '.idx'),
            date_idx_path)
        shutil.copy(
            os.path.join(test_imagery_path,
                            config_prefix + '-' + date + '.pjg'),
            date_data_path)

        idx_path = os.path.join(self.mrf_zenjpeg_source_endpoint_path_date_yeardir,
                                '${YYYY}/${filename}.idx')
        data_path = os.path.join(self.mrf_zenjpeg_source_endpoint_path_date_yeardir,
                                 '${YYYY}/${filename}.pjg')

        # Build layer config
        data_config = 'DataFile ' + data_path
        bands = {'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{idx_path}', idx_path), ('{data_config}', data_config),
             ('{skipped_levels}', '0' if size_x == size_y else '1')])

        mod_mrf_config_path = os.path.join(self.mrf_zenjpeg_source_endpoint_path_date_yeardir,
                                           config_prefix + '.config')

        with open(mod_mrf_config_path, 'w+') as f:
            f.write(mod_mrf_config)

        redis_data = [
            ('test_zenjpeg_convert_mrf_date_yeardir_ZENJPEG', '2012-02-22',
             '2012-02-22/2012-02-22/P1D'),
        ]
        seed_redis_data(redis_data)
        self.redis_layers.append(redis_data)

    @classmethod
    def setup_zenjpeg_convert_mrf_date_yeardir(self):
        # Configure mod_mrf setup
        size_x = 20480
        size_y = 10240
        tile_size = 512
        image_type = "png"
        tilematrixset = '2km'
        year = '2012'

        config_prefix = 'test_zenjpeg_convert_mrf_date_yeardir'

        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.mrf_zenjpeg_convert_endpoint_path_date_yeardir = os.path.join(
            self.endpoint_path, layer_path)
        self.mrf_url_date = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_mrf, config_prefix)
        apache_config = bulk_replace(
            MOD_CONVERT_DATE_APACHE_TEMPLATE,
            [('{config_path}', self.mrf_zenjpeg_convert_endpoint_path_date_yeardir),
             ('{config_files_paths}',
              os.path.join(self.mrf_zenjpeg_source_endpoint_path_date_yeardir,
                           'test_zenjpeg_convert_mrf_date_yeardir_ZENJPEG' + '.config') + " " \
                            + os.path.join(self.mrf_zenjpeg_convert_endpoint_path_date_yeardir,
                           'test_zenjpeg_convert_mrf_date_yeardir' + '_mod_convert.config')),
             ('{convert_source}', '/mod_wmts_wrapper_mrf/${layer_src}_ZENJPEG/default/${date}/2km/ .jpeg'),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset), ('{year_dir}', 'On')])

        self.mod_mrf_zenjpeg_convert_apache_config_path_date_yeardir = os.path.join(
            apache_conf_dir, config_prefix + '.conf')
        with open(self.mod_mrf_zenjpeg_convert_apache_config_path_date_yeardir, 'w+') as f:
            f.write(apache_config)

        # Copy test imagery
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(
            self.mrf_zenjpeg_convert_endpoint_path_date_yeardir, ignore_existing=True)

        date = '2012053000000'
        yeardir = os.path.join(self.mrf_zenjpeg_convert_endpoint_path_date_yeardir,
                                date[:4])

        make_dir_tree(yeardir, ignore_existing=True)

        date_idx_path = os.path.join(yeardir,
                                        config_prefix + '-' + date + '.idx')
        date_data_path = os.path.join(yeardir,
                                        config_prefix + '-' + date + '.pjg')

        idx_path = os.path.join(self.mrf_zenjpeg_convert_endpoint_path_date_yeardir,
                                '${YYYY}/${filename}.idx')
        data_path = os.path.join(self.mrf_zenjpeg_convert_endpoint_path_date_yeardir,
                                 '${YYYY}/${filename}.pjg')

        # Build layer config
        data_config = 'DataFile ' + data_path
        bands = {'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{idx_path}', idx_path), ('{data_config}', data_config),
             ('{skipped_levels}', '0' if size_x == size_y else '1')])

        mod_mrf_config_path = os.path.join(self.mrf_zenjpeg_convert_endpoint_path_date_yeardir,
                                           config_prefix + '.config')

        with open(mod_mrf_config_path, 'w+') as f:
            f.write(mod_mrf_config)

        # Build convert config
        empty_tile = 'Blank_RGB_512_ZEN.jpg'
        empty_tile_path = '/etc/onearth/empty_tiles/'
        make_dir_tree(empty_tile_path, ignore_existing=True)
        shutil.copy(
            os.path.join(test_imagery_path,
                            empty_tile),
            empty_tile_path)
        bands = {'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_convert_config = bulk_replace(
            MOD_CONVERT_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{skipped_levels}', '0' if size_x == size_y else '1'),
             ('{empty_tile}', os.path.join(empty_tile_path, empty_tile))])

        mod_convert_config_path = os.path.join(self.mrf_zenjpeg_convert_endpoint_path_date_yeardir,
                                           config_prefix + '_mod_convert.config')

        with open(mod_convert_config_path, 'w+') as f:
            f.write(mod_convert_config)

        redis_data = [
            ('test_zenjpeg_convert_mrf_date_yeardir', '2012-02-22',
             '2012-02-22/2012-02-22/P1D'),
        ]
        seed_redis_data(redis_data)
        self.redis_layers.append(redis_data)

    @classmethod
    def setup_brunsli_source_mrf_date_yeardir(self):
        # Configure mod_mrf setup
        size_x = 20480
        size_y = 10240
        tile_size = 512
        image_type = "jpeg"
        tilematrixset = '2km'
        year = '2021'  # Line up with date string at end of file name

        config_prefix = 'test_brunsli_source_mrf_date_yeardir'

        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.mrf_brunsli_source_endpoint_path_date_yeardir = os.path.join(
            self.endpoint_path, layer_path)
        self.mrf_url_date = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_mrf, config_prefix)
        brunsli_handling_block = '\nHeader set Content-Type "image/jpeg"\n'
        brunsli_handling_block += '        SetOutputFilter DBRUNSLI\n'
        apache_config = bulk_replace(
            MOD_MRF_DATE_APACHE_TEMPLATE,
            [('{config_path}',
              self.mrf_brunsli_source_endpoint_path_date_yeardir),
             ('{config_file_path}',
              os.path.join(self.mrf_brunsli_source_endpoint_path_date_yeardir,
                           config_prefix + '.config')),
             ('{alias}', self.endpoint_prefix_mrf),
             ('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset), ('{year_dir}', 'On' + brunsli_handling_block)])

        self.mod_mrf_brunsli_source_apache_config_path_date_yeardir = (
            os.path.join(
            apache_conf_dir, config_prefix + '.conf'))
        with open(self.mod_mrf_brunsli_source_apache_config_path_date_yeardir,
                  'w+') as f:
            f.write(apache_config)

        # Copy test imagery
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(
            self.mrf_brunsli_source_endpoint_path_date_yeardir,
            ignore_existing=True)

        date = '2021100000000'
        yeardir = os.path.join(
            self.mrf_brunsli_source_endpoint_path_date_yeardir,
            date[:4])

        make_dir_tree(yeardir, ignore_existing=True)

        date_idx_path = os.path.join(yeardir,
                                     config_prefix + '-' + date + '.idx')
        date_data_path = os.path.join(yeardir,
                                      config_prefix + '-' + date + '.pjg')
        shutil.copy(
            os.path.join(test_imagery_path,
                         config_prefix + '-' + date + '.idx'),
            date_idx_path)
        shutil.copy(
            os.path.join(test_imagery_path,
                         config_prefix + '-' + date + '.pjg'),
            date_data_path)

        idx_path = os.path.join(
            self.mrf_brunsli_source_endpoint_path_date_yeardir,
            '${YYYY}/${filename}.idx')
        data_path = os.path.join(
            self.mrf_brunsli_source_endpoint_path_date_yeardir,
            '${YYYY}/${filename}.pjg')

        # Build layer config
        data_config = 'DataFile ' + data_path
        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{idx_path}', idx_path), ('{data_config}', data_config),
             ('{skipped_levels}', '0' if size_x == size_y else '1')])

        mod_mrf_config_path = os.path.join(
            self.mrf_brunsli_source_endpoint_path_date_yeardir,
            config_prefix + '.config')

        with open(mod_mrf_config_path, 'w+') as f:
            f.write(mod_mrf_config)

        redis_data = [
            ('test_brunsli_source_mrf_date_yeardir', '2021-04-10',
             '2021-04-10/2021-04-10/P1D'),
        ]
        seed_redis_data(redis_data)
        self.redis_layers.append(redis_data)

    @classmethod
    def setup_mrf_reproject_paletted(self):
        """Set up a small paletted source with one empty source page."""
        config_prefix = 'test_reproject_paletted'
        src_tilematrixset = '16km'
        # Use the same registered test tile matrix set name as the other
        # reproject tests. The generated source fixture is intentionally much
        # smaller than the real Level3 grid.
        tilematrixset = 'GoogleMapsCompatible_Level3'
        test_imagery_path = os.path.join(
            os.getcwd(), 'mod_wmts_wrapper_test_data')
        source_path = '/{}/{}/default/{}'.format(
            self.endpoint_prefix_mrf, config_prefix, src_tilematrixset)

        mrf_layer_path = os.path.join(
            self.endpoint_path, config_prefix, 'default', src_tilematrixset)
        reproject_layer_path = os.path.join(
            self.reproj_endpoint_path, config_prefix, 'default', tilematrixset)
        make_dir_tree(mrf_layer_path, ignore_existing=True)
        make_dir_tree(reproject_layer_path, ignore_existing=True)

        mrf_apache_config = bulk_replace(
            MOD_MRF_PALETTED_NODATE_APACHE_TEMPLATE,
            [('{endpoint_path}', self.endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', src_tilematrixset),
             ('{config_file_path}', os.path.join(
                 mrf_layer_path, config_prefix + '.config')),
             ('{alias}', self.endpoint_prefix_mrf)])
        self.mod_mrf_apache_config_path_paletted = os.path.join(
            apache_conf_dir, config_prefix + '_mrf.conf')
        with open(self.mod_mrf_apache_config_path_paletted, 'w+') as f:
            f.write(mrf_apache_config)

        idx_path = os.path.join(mrf_layer_path, config_prefix + '.idx')
        data_path = os.path.join(mrf_layer_path, config_prefix + '.ppg')
        shutil.copy(os.path.join(test_imagery_path,
                                 'test_reproject_paletted.idx'), idx_path)
        shutil.copy(os.path.join(test_imagery_path,
                                 'test_reproject_paletted.ppg'), data_path)
        empty_tile_path = '/etc/onearth/empty_tiles/'
        make_dir_tree(empty_tile_path, ignore_existing=True)
        empty_tile = os.path.join(empty_tile_path, config_prefix + '_empty.png')
        shutil.copy(os.path.join(os.getcwd(), 'mrfgen_files', 'empty_tiles',
                                 'Blank_RGBA_512.png'), empty_tile)

        mrf_config = bulk_replace(
            MOD_MRF_CONFIG_TEMPLATE,
            [('{size_x}', 2048), ('{size_y}', 512), ('{bands}', 1),
             ('{tile_size_x}', 512), ('{tile_size_y}', 512),
             ('{idx_path}', idx_path), ('{data_config}', 'DataFile ' + data_path),
             ('{skipped_levels}', '0')])
        mrf_config += 'EmptyTile {}\n'.format(empty_tile)
        with open(os.path.join(mrf_layer_path, config_prefix + '.config'), 'w+') as f:
            f.write(mrf_config)

        reproject_apache_config = bulk_replace(
            MOD_REPROJECT_PALETTED_NODATE_APACHE_TEMPLATE,
            [('{endpoint_path}', self.reproj_endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset),
             ('{src_config}', os.path.join(
                 reproject_layer_path, config_prefix + '_src.config')),
             ('{dest_config}', os.path.join(
                 reproject_layer_path, config_prefix + '_dest.config')),
             ('{src_path}', source_path)])
        self.mod_reproj_apache_config_path_paletted = os.path.join(
            apache_conf_dir, config_prefix + '_reproject.conf')
        with open(self.mod_reproj_apache_config_path_paletted, 'w+') as f:
            f.write(reproject_apache_config)

        src_config = bulk_replace(
            MOD_REPROJECT_SRC_CONFIG_TEMPLATE,
            [('{size_x}', 2048), ('{size_y}', 512), ('{bands}', 1),
             ('{tile_size_x}', 512), ('{tile_size_y}', 512),
             ('{skipped_levels}', '0'), ('{projection}', 'EPSG:4326'),
             ('{bbox}', '-180.0,-90.0,180.0,90.0')])
        src_config += 'Format image/png\n'
        dest_config = bulk_replace(
            MOD_REPROJECT_DEST_CONFIG_TEMPLATE,
            [('{size_x}', 2048), ('{size_y}', 2048), ('{bands}', 1),
             ('{tile_size_x}', 256), ('{tile_size_y}', 256),
             ('{skipped_levels}', '1'), ('{projection}', 'EPSG:3857'),
             ('{bbox}', '-20037508.34278925,-20037508.34278925,20037508.34278925,20037508.34278925'),
             ('{mime}', 'image/png')]).replace('Nearest Off', 'Nearest On')
        with open(os.path.join(reproject_layer_path, config_prefix + '_src.config'), 'w+') as f:
            f.write(src_config)
        with open(os.path.join(reproject_layer_path, config_prefix + '_dest.config'), 'w+') as f:
            f.write(dest_config)

    @classmethod
    def setup_mrf_reproject_nodate(self):
        size_x = 2560
        size_y = 1280
        tile_size = 512
        image_type = 'jpeg'
        src_tilematrixset = '16km'
        tilematrixset = 'GoogleMapsCompatible_Level3'

        config_prefix = 'test_reproject_nodate'
        src_path = '/{}/test_mrf_nodate/default/{}'.format(
            self.endpoint_prefix_mrf, src_tilematrixset)
        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.reproj_endpoint_path_nodate = os.path.join(
            self.reproj_endpoint_path, layer_path)
        self.reproject_url_nodate = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_reproject, config_prefix)
        src_config_path = os.path.join(self.reproj_endpoint_path_nodate,
                                       config_prefix + '_src.config')
        dest_config_path = os.path.join(self.reproj_endpoint_path_nodate,
                                        config_prefix + '_dest.config')
        apache_config = bulk_replace(
            MOD_REPROJECT_NODATE_APACHE_TEMPLATE,
            [('{config_path}', self.reproj_endpoint_path_nodate),
             ('{src_config}', src_config_path),
             ('{dest_config}', dest_config_path),
             ('{alias}', self.endpoint_prefix_reproject),
             ('{endpoint_path}', self.reproj_endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset), ('{year_dir}', 'Off'),
             ('{src_postfix}', '.jpg'),
             ('{src_path}', src_path)])

        self.mod_reproj_apache_config_path_nodate = os.path.join(
            apache_conf_dir, config_prefix + '.conf')
        with open(self.mod_reproj_apache_config_path_nodate, 'w+') as f:
            f.write(apache_config)

        # Copy test imagery
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(self.reproj_endpoint_path_nodate, ignore_existing=True)
        idx_path = os.path.join(self.reproj_endpoint_path_nodate,
                                config_prefix + '.idx')
        data_path = os.path.join(self.reproj_endpoint_path_nodate,
                                 config_prefix + '.pjg')
        shutil.copy(
            os.path.join(test_imagery_path, config_prefix + '.idx'), idx_path)
        shutil.copy(
            os.path.join(test_imagery_path, config_prefix + '.pjg'), data_path)

        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        # Build layer config
        mod_reproj_src_config = bulk_replace(
            MOD_REPROJECT_SRC_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{skipped_levels}', '0' if size_x == size_y else '1'),
             ('{projection}', 'EPSG:4326'),
             ('{bbox}', '-180.0,-90.0,180.0,90.0')])

        mod_reproj_src_config_path = os.path.join(
            self.reproj_endpoint_path_nodate, config_prefix + '.config')

        with open(src_config_path, 'w+') as f:
            f.write(mod_reproj_src_config)

        reproj_size_x = 2048
        reproj_size_y = 2048
        reproj_tile_size = 256
        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_reproj_dest_config = bulk_replace(
            MOD_REPROJECT_DEST_CONFIG_TEMPLATE,
            [('{size_x}', reproj_size_x), ('{size_y}', reproj_size_y),
             ('{bands}', bands),
             ('{tile_size_x}', reproj_tile_size),
             ('{tile_size_y}', reproj_tile_size),
             ('{skipped_levels}', '0' if size_x == size_y else '1'),
             ('{projection}', 'EPSG:3857'),
             ('{bbox}',
              '-20037508.34278925,-20037508.34278925,20037508.34278925,20037508.34278925'), 
             ('{mime}', 'image/jpeg')])

        mod_reproj_dest_config_path = os.path.join(
            self.reproj_endpoint_path_nodate, config_prefix + '.config')

        with open(dest_config_path, 'w+') as f:
            f.write(mod_reproj_dest_config)

    @classmethod
    def setup_mrf_reproject_date(self):
        size_x = 2560
        size_y = 1280
        tile_size = 512
        image_type = 'jpeg'
        src_tilematrixset = '16km'
        tilematrixset = 'GoogleMapsCompatible_Level3'

        config_prefix = 'test_reproject_date'
        src_path = '/{}/test_mrf_date/default/{}/{}'.format(
                    self.endpoint_prefix_mrf, '${date}', src_tilematrixset)
        # Add Apache config for base imagery layer to be served by mod_mrf
        layer_path = '{}/default/{}'.format(config_prefix, tilematrixset)
        self.reproj_endpoint_path_date = os.path.join(
            self.reproj_endpoint_path, layer_path)
        self.reproject_url_date = '{}/{}/{}'.format(
            base_url, self.endpoint_prefix_reproject, config_prefix)
        src_config_path = os.path.join(self.reproj_endpoint_path_date,
                                       config_prefix + '_src.config')
        dest_config_path = os.path.join(self.reproj_endpoint_path_date,
                                        config_prefix + '_dest.config')
        apache_config = bulk_replace(
            MOD_REPROJECT_DATE_APACHE_TEMPLATE,
            [('{config_path}', self.reproj_endpoint_path_date),
             ('{mime}', 'image/' + image_type),
             ('{src_config}', src_config_path),
             ('{dest_config}', dest_config_path),
             ('{alias}', self.endpoint_prefix_reproject),
             ('{endpoint_path}', self.reproj_endpoint_path),
             ('{layer_name}', config_prefix),
             ('{tilematrixset}', tilematrixset), ('{year_dir}', 'Off'),
             ('{src_postfix}', '.jpg'),
             ('{src_path}', src_path)])

        self.mod_reproj_apache_config_path_date = os.path.join(
            apache_conf_dir, config_prefix + '.conf')
        with open(self.mod_reproj_apache_config_path_date, 'w+') as f:
            f.write(apache_config)

        # Copy test imagery
        test_imagery_path = os.path.join(os.getcwd(),
                                         'mod_wmts_wrapper_test_data')
        make_dir_tree(self.reproj_endpoint_path_date, ignore_existing=True)
        idx_path = os.path.join(self.reproj_endpoint_path_date,
                                config_prefix + '.idx')
        data_path = os.path.join(self.reproj_endpoint_path_date,
                                 config_prefix + '.pjg')
        shutil.copy(
            os.path.join(test_imagery_path, config_prefix + '.idx'), idx_path)
        shutil.copy(
            os.path.join(test_imagery_path, config_prefix + '.pjg'), data_path)

        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        # Build layer config
        mod_reproj_src_config = bulk_replace(
            MOD_REPROJECT_SRC_CONFIG_TEMPLATE,
            [('{size_x}', size_x), ('{size_y}', size_y),
             ('{bands}', bands),
             ('{tile_size_x}', tile_size), ('{tile_size_y}', tile_size),
             ('{skipped_levels}', '0' if size_x == size_y else '1'),
             ('{projection}', 'EPSG:4326'),
             ('{bbox}', '-180.0,-90.0,180.0,90.0')])

        mod_reproj_src_config_path = os.path.join(
            self.reproj_endpoint_path_date, config_prefix + '.config')

        with open(src_config_path, 'w+') as f:
            f.write(mod_reproj_src_config)

        reproj_size_x = 2048
        reproj_size_y = 2048
        reproj_tile_size = 256
        bands = {'png': 4, 'lerc': 1, 'lrc': 1}.get(image_type, 3)
        mod_reproj_dest_config = bulk_replace(
            MOD_REPROJECT_DEST_CONFIG_TEMPLATE,
            [('{size_x}', reproj_size_x), ('{size_y}', reproj_size_y),
             ('{bands}', bands),
             ('{tile_size_x}', reproj_tile_size),
             ('{tile_size_y}', reproj_tile_size),
             ('{skipped_levels}',
              '0' if reproj_size_x == reproj_size_y else '1'),
             ('{projection}', 'EPSG:3857'),
             ('{bbox}',
              '-20037508.34278925,-20037508.34278925,20037508.34278925,20037508.34278925'
              ), ('{mime}', 'image/jpeg')])

        mod_reproj_dest_config_path = os.path.join(
            self.reproj_endpoint_path_nodate, config_prefix + '.config')

        with open(dest_config_path, 'w+') as f:
            f.write(mod_reproj_dest_config)

    # REST tests
    def test_REST_bad_layer(self):
        for module in ('mrf', 'reproject'):
            module_url = 'mod_wmts_wrapper_' + module
            test_url = '{}/{}/bogus_layer/default/default/0/0/0.png'.format(
                base_url, module_url)
            test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                            'LAYER', 'LAYER does not exist')

    def test_REST_bad_style(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/bogus_style/{}/{}/0/0/0.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'STYLE', 'STYLE is invalid for LAYER')

    def test_REST_bad_tilematrixset(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                test_url = '{}/{}/{}/default/{}/bad_tms/0/0/0.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default')

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILEMATRIXSET',
                                'TILEMATRIXSET is invalid for LAYER')

    def test_REST_missing_time_returns_tms_error(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                # Time parameter is omitted entirely; should report TMS error, not TIME error
                test_url = '{}/{}/{}/default/bad_tms/0/0/0.jpg'.format(
                    base_url, module_url, layer_name)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILEMATRIXSET',
                                'TILEMATRIXSET is invalid for LAYER')

    def test_REST_malformed_time_returns_time_error(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                # Malformed date (single-digit day); should report TIME error, not TMS error
                test_url = '{}/{}/{}/default/2020-01-6/{}/0/0/0.jpg'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TIME',
                                'Invalid time format, must be YYYY-MM-DD or YYYY-MM-DDThh:mm:ssZ')

    def test_REST_invalid_tilematrix(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/default/{}/{}/10/0/0.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                test_wmts_error(
                    self, test_url, 400, 'TileOutOfRange', 'TILEMATRIX',
                    'TILEMATRIX is out of range, maximum value is 3')

    def test_REST_bad_tilematrix_value(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/default/{}/{}/bogus/0/0.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILEMATRIX',
                                'TILEMATRIX is not a valid integer')

    def test_REST_bad_tilematrix_range(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/default/{}/{}/10/0/0.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                test_wmts_error(self, test_url, 400, 'TileOutOfRange',
                                'TILEMATRIX',
                                'TILEMATRIX is out of range, maximum value is 3')

    def test_REST_row_out_of_range(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/default/{}/{}/0/1/0.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                test_wmts_error(self, test_url, 400, 'TileOutOfRange',
                                'TILEROW',
                                'TILEROW is out of range, maximum value is 0')

    def test_REST_bad_tilerow_value(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/default/{}/{}/0/bogus/0.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILEROW', 'TILEROW is not a valid integer')

    def test_REST_tilecol_out_of_range(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/default/{}/{}/0/0/10.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                errmsg = 'TILECOL is out of range, maximum value is {}'.format(
                    '0' if module == 'reproject' else '1')
                test_wmts_error(self, test_url, 400, 'TileOutOfRange',
                                'TILECOL', errmsg)

    def test_REST_bad_tilecol_value(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/default/{}/{}/0/0/bogus.jpg'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILECOL', 'TILECOL is not a valid integer')

    def test_REST_bad_format(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/{}/default/{}/{}/0/0/0.bogus'.format(
                    base_url, module_url, layer_name,
                    '' if fmt == 'nodate' else 'default', tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'FORMAT', 'FORMAT is invalid for LAYER')
                
    def test_REST_bad_url(self):
        for module in ('mrf', 'reproject'):
            module_url = 'mod_wmts_wrapper_' + module
            test_url = '{}/{}/0.png'.format(
                base_url, module_url)
            test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                            'LAYER', 'LAYER does not exist')

    # KvP Tests

    # Missing parameters
    def test_kvp_missing_request(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?layer={}&version=1.0.0&service=wmts&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'REQUEST', 'Missing REQUEST parameter')

    def test_kvp_missing_service(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?layer={}&version=1.0.0&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'SERVICE', 'Missing SERVICE parameter')

    def test_kvp_missing_version(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'VERSION', 'Missing VERSION parameter')

    def test_kvp_missing_layer(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'LAYER', 'Missing LAYER parameter')

    def test_kvp_missing_format(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'FORMAT', 'Missing FORMAT parameter')

    def test_kvp_missing_tilematrixset(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'TILEMATRIXSET',
                                'Missing TILEMATRIXSET parameter')

    def test_kvp_missing_tilematrix(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'TILEMATRIX', 'Missing TILEMATRIX parameter')

    def test_kvp_missing_tilerow(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'TILEROW', 'Missing TILEROW parameter')

    def test_kvp_missing_tilecol(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'MissingParameterValue',
                                'TILECOL', 'Missing TILECOL parameter')

    # # Invalid parameters
    def test_kvp_bad_service(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=tmnt&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'SERVICE', 'Unrecognized service')

    def test_kvp_bad_request(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=a_reasonable&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 501, 'OperationNotSupported',
                                'REQUEST', 'The request type is not supported')

    def test_kvp_bad_version(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=3.2.1&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'VERSION', 'VERSION is invalid')

    def test_kvp_bad_layer(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'bogus'

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'LAYER', 'LAYER does not exist')

    def test_kvp_bad_style(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0&style=shaolin'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'STYLE', 'STYLE is invalid for LAYER')

    def test_kvp_bad_format(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/png&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'FORMAT', 'FORMAT is invalid for LAYER')

    def test_kvp_bad_tilematrixset(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level34' if module == 'reproject' else '19km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILEMATRIXSET',
                                'TILEMATRIXSET is invalid for LAYER')

    def test_kvp_bad_tilematrix_value(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=morpheus&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILEMATRIX',
                                'TILEMATRIX is not a valid integer')

    def test_kvp_bad_tilerow_value(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=ronan_farrow&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILEROW', 'TILEROW is not a valid integer')

    def test_kvp_bad_tilecol_value(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=colm_meany'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'InvalidParameterValue',
                                'TILECOL', 'TILECOL is not a valid integer')

    def test_kvp_invalid_tilematrix_(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=43&tilerow=0&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(
                    self, test_url, 400, 'TileOutOfRange', 'TILEMATRIX',
                    'TILEMATRIX is out of range, maximum value is 3')

    def test_kvp_tilerow_out_of_range(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=8&tilecol=0'.format(
                    base_url, module_url, layer_name, tms)

                test_wmts_error(self, test_url, 400, 'TileOutOfRange',
                                'TILEROW',
                                'TILEROW is out of range, maximum value is 0')

    def test_kvp_tilecol_out_of_range(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=5'.format(
                    base_url, module_url, layer_name, tms)

                errmsg = 'TILECOL is out of range, maximum value is {}'.format(
                    '0' if module == 'reproject' else '1')
                test_wmts_error(self, test_url, 400, 'TileOutOfRange',
                                'TILECOL', errmsg)

    def test_kvp_bad_time_format(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir', 'nodate'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0&time=86753-09'.format(
                    base_url, module_url, layer_name, tms)
                test_wmts_error(
                    self, test_url, 400, 'InvalidParameterValue', 'TIME',
                    'Invalid time format, must be YYYY-MM-DD or YYYY-MM-DDThh:mm:ssZ'
                )
                
    def test_kvp_bad_time_out_of_range(self):
        for module in ('mrf', 'reproject'):
            for fmt in ('date', 'date_yeardir'):
                if module == 'reproject' and fmt == 'date_yeardir':
                    continue

                module_url = 'mod_wmts_wrapper_' + module
                layer_name = 'test_{}_{}'.format(module, fmt)

                tms = 'GoogleMapsCompatible_Level3' if module == 'reproject' else '16km'
                test_url = '{}/{}/wmts.cgi?version=1.0.0&layer={}&service=wmts&request=gettile&format=image/jpeg&tilematrixset={}&tilematrix=0&tilerow=0&tilecol=0&time=2020-01-01'.format(
                    base_url, module_url, layer_name, tms)
                if module == 'reproject':
                    self.assertTrue(check_response_code(test_url, 200, 'Not Found'))
                else:
                    self.assertTrue(check_response_code(test_url, 404, 'Not Found'))

    # Tile Handling
    def test_mod_mrf_nodate_tile(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_nodate/default/16km/0/0/0.jpg'

        ref_hash = '3f84501587adfe3006dcbf59e67cd0a3'
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, ref_hash), errstring)

    def test_mod_mrf_date_tile_default(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date/default/default/16km/0/0/0.jpg'

        ref_hash = '3f84501587adfe3006dcbf59e67cd0a3'
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, ref_hash), errstring)

    def test_mod_mrf_date_tile(self):
        for test in [('2012-01-01', '3f84501587adfe3006dcbf59e67cd0a3'),
                     ('2015-01-01', '9b38d90baeeebbcadbc8560a29481a5e')]:
            tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date/default/{}/16km/0/0/0.jpg'.format(
                test[0])

            errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
                tile_url)
            self.assertTrue(check_tile_request(tile_url, test[1]), errstring)
    
    
    def test_mod_mrf_datetime_milliseconds_tile(self):
        for test in [('2012-01-01T12:00:00.000Z', '3f84501587adfe3006dcbf59e67cd0a3'),
                     ('2015-01-01T12:00:00.000Z', '9b38d90baeeebbcadbc8560a29481a5e')]:
            tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date/default/{}/16km/0/0/0.jpg'.format(
                test[0])

            errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
                tile_url)
            self.assertTrue(check_tile_request(tile_url, test[1]), errstring)
    
    def test_kvp_mod_mrf_datetime_milliseconds_tile(self):
        for test in [('2012-01-01T12:00:00.000Z', '3f84501587adfe3006dcbf59e67cd0a3'),
                     ('2015-01-01T12:00:00.000Z', '9b38d90baeeebbcadbc8560a29481a5e')]:
            tile_url = 'http://localhost/mod_wmts_wrapper_mrf/wmts.cgi?version=1.0.0&layer=test_mrf_date&service=wmts&request=gettile&format=image/jpeg&tilematrixset=16km&tilematrix=0&tilerow=0&tilecol=0&time={}'.format(
                test[0])

            errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
                tile_url)
            self.assertTrue(check_tile_request(tile_url, test[1]), errstring)

    def test_mod_mrf_nodate_tile_headers(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_nodate/default/16km/0/0/0.jpg'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, 'test_mrf_nodate', 'test_mrf_nodate', 'default', '')

    def test_mod_mrf_defaultdate_tile_headers(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date/default/default/16km/0/0/0.jpg'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, 'test_mrf_date', 'test_mrf_date', 'default', '2012-01-01T00:00:00Z')

    def test_mod_mrf_date_tile_headers(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date/default/2012-03-11/16km/0/0/0.jpg'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, 'test_mrf_date', 'test_mrf_date', '2012-03-11', '2012-01-01T00:00:00Z')

    def test_mod_mrf_best_tile_headers(self):
        tile_url = f'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date/default/2013-01-01/16km/0/0/0.jpg'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, 'test_mrf_date', 'test_mrf_date-BEST', '2013-01-01', '2013-01-01T00:00:00Z')

    def test_mod_mrf_version_chip_static_tile_headers(self):
        # Hyphen inside the version chip must not be treated as an appended date
        tile_url = f'http://localhost/mod_wmts_wrapper_mrf/{GEDI_VERSION_LAYER}/default/default/16km/0/0/0.jpg'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, GEDI_VERSION_LAYER, GEDI_VERSION_LAYER, 'default', '1900-01-01T00:00:00Z')

    def test_mod_mrf_version_chip_dated_tile_headers(self):
        tile_url = f'http://localhost/mod_wmts_wrapper_mrf/{DATED_VERSION_LAYER}/default/2012-01-01/16km/0/0/0.jpg'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, DATED_VERSION_LAYER, DATED_VERSION_LAYER, '2012-01-01', '2012-01-01T00:00:00Z')

    def test_mod_mrf_no_hyphen_static_tile_headers(self):
        tile_url = f'http://localhost/mod_wmts_wrapper_mrf/{MODIS_VERSION_LAYER}/default/default/16km/0/0/0.jpg'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, MODIS_VERSION_LAYER, MODIS_VERSION_LAYER, 'default', '1900-01-01T00:00:00Z')

    def test_mod_mrf_date_tile_yeardir(self):
        for test in [('2012-01-01', '3f84501587adfe3006dcbf59e67cd0a3'),
                     ('2015-01-01', '9b38d90baeeebbcadbc8560a29481a5e')]:
            tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date/default/{}/16km/0/0/0.jpg'.format(
                test[0])

            errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
                tile_url)
            self.assertTrue(check_tile_request(tile_url, test[1]), errstring)
            
    def test_mod_mrf_date_tile_daydir(self):
        # Sub-daily YYYY/DDD directory layout. Both dates are Jan 1 (DDD=001).
        # Imagery is byte-identical to the flat test_mrf_date layer, so the
        # served tiles hash to the same known values.
        for test in [('2012-01-01', '3f84501587adfe3006dcbf59e67cd0a3'),
                     ('2015-01-01', '9b38d90baeeebbcadbc8560a29481a5e')]:
            tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date_daydir/default/{}/16km/0/0/0.jpg'.format(
                test[0])

            errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
                tile_url)
            self.assertTrue(check_tile_request(tile_url, test[1]), errstring)

    def test_mod_mrf_date_out_of_range(self):
        for test in [('2000-01-01','2020-01-01')]:
            tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_mrf_date/default/{}/16km/0/0/0.jpg'.format(
                test[0])
            self.assertTrue(check_response_code(tile_url, 404, 'Not Found'))

    def test_mod_reproject_paletted_empty_source_tile(self):
        tile_url = (
            'http://localhost/mod_wmts_wrapper_reproject/'
            'test_reproject_paletted/default/GoogleMapsCompatible_Level3/0/0/0.png')
        response = requests.get(tile_url)
        self.assertEqual(response.status_code, 200)

        width, height, rows, info = png.Reader(bytes=response.content).read()
        self.assertEqual((width, height), (256, 256))
        self.assertEqual(info['planes'], 1)
        self.assertEqual(info['bitdepth'], 8)

        # The source fixture contains one data page and one empty page. The
        # empty page must be written with its transparent palette index (255),
        # not zero, which is opaque white in this fixture's palette.
        pixels = {pixel for row in rows for pixel in row}
        self.assertIn(1, pixels)
        self.assertIn(255, pixels)
        self.assertNotIn(0, pixels)

    def test_mod_reproject_nodate_tile(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_reproject/test_reproject_nodate/default/GoogleMapsCompatible_Level3/0/0/0.jpg'

        ref_hash = '40415cd98d46400e7b3f82dd2c250733'
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, ref_hash), errstring)

    def test_mod_reproject_default_tile(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_reproject/test_reproject_date/default/default/GoogleMapsCompatible_Level3/0/0/0.jpg'

        ref_hash = '0014655736ea54b495da5c7d657a862d'
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, ref_hash), errstring)

    def test_mod_reproject_date_tile(self):
        for test in [('2012-01-01', '0014655736ea54b495da5c7d657a862d'),
                     ('2015-01-01', '9572d5cc94ba7c494d123a61dbce8cac')]:
            tile_url = 'http://localhost/mod_wmts_wrapper_reproject/test_reproject_date/default/{}/GoogleMapsCompatible_Level3/0/0/0.jpg'.format(
                test[0])

            errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
                tile_url)
            self.assertTrue(check_tile_request(tile_url, test[1]), errstring)
            
    def test_zenjpeg_source_mrf_date_yeardir_tile(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_zenjpeg_convert_mrf_date_yeardir_ZENJPEG/default/2012-02-22/2km/0/0/0.jpg'

        ref_hash = 'c6d8c3f38079ef866fb0b681b486296e'
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, ref_hash), errstring)

    def test_zenjpeg_convert_mrf_date_yeardir_tile(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_zenjpeg_convert_mrf_date_yeardir/default/2012-02-22/2km/0/0/0.png'

        ref_hash = '87b982f7b24fd221af5adf0f551bb2d4'
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, ref_hash), errstring)

    def test_zenjpeg_convert_mrf_date_yeardir_tile_jpeg(self):
        # This requests a tile containing no transparency, expecting a JPG response with PNG file extension
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_zenjpeg_convert_mrf_date_yeardir/default/2012-02-22/2km/2/1/1.png'

        ref_hash = '2df5ac8f7f3d44e0dfe1570102ec3dc7'
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, ref_hash), errstring)

    def test_zenjpeg_convert_png_tile_headers(self):
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_zenjpeg_convert_mrf_date_yeardir/default/2012-02-22/2km/0/0/0.png'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, 'test_zenjpeg_convert_mrf_date_yeardir', 'test_zenjpeg_convert_mrf_date_yeardir', '2012-02-22', '2012-02-22T00:00:00Z')

    def test_zenjpeg_convert_jpeg_passthrough_tile_headers(self):
        # Tile with no transparency is passed through as JPEG by mod_convert
        tile_url = 'http://localhost/mod_wmts_wrapper_mrf/test_zenjpeg_convert_mrf_date_yeardir/default/2012-02-22/2km/2/1/1.png'

        response = get_url(tile_url)
        headers = response.getheaders()

        check_layer_headers(self, headers, 'test_zenjpeg_convert_mrf_date_yeardir', 'test_zenjpeg_convert_mrf_date_yeardir', '2012-02-22', '2012-02-22T00:00:00Z')

    def test_brunsli_mrf_date_yeardir_tile_REST(self):
        tile_url = ('http://localhost/mod_wmts_wrapper_mrf'
                    '/test_brunsli_source_mrf_date_yeardir/default/2021-04-10'
                    '/2km/0/0/0.jpg')

        ref_hash = 'd2208e6494ef76b1ad36a58fb5339717'
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, ref_hash), errstring)

    def test_brunsli_mrf_date_yeardir_tile_kvp(self):
        test = ('2021-04-10T00:00:00.000Z', 'd2208e6494ef76b1ad36a58fb5339717')
        tile_url = ('http://localhost/mod_wmts_wrapper_mrf/wmts.cgi?version=1.0.0&layer=test_brunsli_source_mrf_date_yeardir&service=wmts&request=gettile&format=image/jpeg&tilematrixset=2km&tilematrix=0&tilerow=0&tilecol=0&time={}').format(test[0])
        errstring = 'Tile at URL:{} was not the same as what was expected.'.format(
            tile_url)
        self.assertTrue(check_tile_request(tile_url, test[1]), errstring)

    @classmethod
    def tearDownClass(self):
        shutil.rmtree(self.base_tmp_path)
        os.remove(self.mod_mrf_apache_config_path_date)
        os.remove(self.mod_mrf_apache_config_path_date_yeardir)
        os.remove(self.mod_mrf_apache_config_path_date_daydir)
        os.remove(self.mod_mrf_apache_config_path_nodate)
        for path in self.mod_mrf_apache_config_paths_version:
            os.remove(path)
        os.remove(self.mod_reproj_apache_config_path_date)
        os.remove(self.mod_reproj_apache_config_path_nodate)
        os.remove(self.mod_mrf_apache_config_path_paletted)
        os.remove(self.mod_reproj_apache_config_path_paletted)
        os.remove('/etc/onearth/empty_tiles/test_reproject_paletted_empty.png')
        os.remove(self.time_service_test_config_dest_path)
        os.remove(self.base_apache_path)
        os.remove(self.mod_mrf_brunsli_source_apache_config_path_date_yeardir)
        os.remove(self.mod_mrf_zenjpeg_source_apache_config_path_date_yeardir)
        os.remove(self.mod_mrf_zenjpeg_convert_apache_config_path_date_yeardir)

        for layer in self.redis_layers:
            remove_redis_layer(layer)
        restart_apache()


if __name__ == '__main__':
    # Parse options before running tests
    parser = OptionParser()
    parser.add_option(
        '-o',
        '--output',
        action='store',
        type='string',
        dest='outfile',
        default='test_mod_wmts_wrapper_err_results.xml',
        help=
        'Specify XML output file (default is test_mod_wmts_wrapper_err_results.xml'
    )
    parser.add_option(
        '-s',
        '--start_server',
        action='store_true',
        dest='start_server',
        help='Load test configuration into Apache and quit (for debugging)')
    parser.add_option(
        '-l',
        '--conf_location',
        action='store',
        dest='apache_conf_dir',
        help=
        'Apache config location to install test files to (default is /etc/httpd/conf.d)',
        default=apache_conf_dir)
    parser.add_option(
        '-u',
        '--base_url',
        action='store',
        dest='base_url',
        help=
        'Base url for the Apache install on this machine (default is http://localhost)',
        default=base_url)
    (options, args) = parser.parse_args()

    # Set the globals for these tests
    apache_conf_dir = options.apache_conf_dir
    base_url = options.base_url

    # --start_server option runs the test Apache setup, then quits.
    if options.start_server:
        TestModWmtsWrapper.setUpClass()
        sys.exit(
            'Apache has been loaded with the test configuration. No tests run.'
        )

    # Have to delete the arguments as they confuse unittest
    del sys.argv[1:]

    with open(options.outfile, 'wb') as f:
        print('\nStoring test results in "{0}"'.format(options.outfile))
        unittest.main(testRunner=xmlrunner.XMLTestRunner(output=f))
