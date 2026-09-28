#!/usr/bin/env python3

# Copyright (c) 2002-2018, California Institute of Technology.
# All rights reserved.  Based on Government Sponsored Research under contracts NAS7-1407 and/or NAS7-03001.
#
# 1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.
# 2. Redistributions in binary form must reproduce the above copyright notice,
#    this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.
# 3. Neither the name of the California Institute of Technology (Caltech), its operating division the Jet Propulsion Laboratory (JPL),
#    the National Aeronautics and Space Administration (NASA), nor the names of its contributors may be used to
#    endorse or promote products derived from this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING,
# BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED.
# IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
# OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS;
# OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
# (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

#
# Tests for oe2_wms_configure.py (MapServer mapfile generation)
#

import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import xmlrunner
from functools import partialmethod
from http.server import HTTPServer, SimpleHTTPRequestHandler
from optparse import OptionParser
from pathlib import Path

DEBUG = False

# Where oe2_wms_configure.py has to run from -- it loads its 'template.map' relative to the CWD
WMS_SERVICE_DIR = '/home/oe2/onearth/docker/wms_service'
WMS_CONFIGURE = '/usr/bin/oe2_wms_configure.py'
# oe2_wms_configure.py appends its <Directory> block to this file, so it has to exist
APACHE_CONFIG = '/etc/httpd/conf.d/oe2_wms.conf'
SHAPEFILE_DIR = '/onearth/shapefiles'


class TestWMSConfigure(unittest.TestCase):

    @classmethod
    def setUpClass(self):
        self.test_data_path = os.path.join(os.getcwd(), 'wms_configure_test_data')
        self.tmp_path = tempfile.mkdtemp(prefix='wms_configure_')

        # oe2_wms_configure.py pulls the source WMTS GetCapabilities over HTTP, so serve the
        # canned one from the test data directory
        handler = type(
            'GCRequestHandler', (SimpleHTTPRequestHandler, ),
            {'__init__': partialmethod(SimpleHTTPRequestHandler.__init__, directory=self.test_data_path),
             'log_message': lambda *args, **kwargs: None})
        self.gc_server = HTTPServer(('127.0.0.1', 0), handler)
        self.gc_port = self.gc_server.server_port
        self.gc_thread = threading.Thread(target=self.gc_server.serve_forever, daemon=True)
        self.gc_thread.start()

        Path(APACHE_CONFIG).parent.mkdir(parents=True, exist_ok=True)
        Path(APACHE_CONFIG).touch()

        self.mapfile = self.generate_mapfile(self)

    @classmethod
    def tearDownClass(self):
        self.gc_server.shutdown()
        shutil.rmtree(self.tmp_path, ignore_errors=True)

    def generate_mapfile(self):
        """Runs oe2_wms_configure.py over the test layer configs and returns the generated mapfile."""
        layers_path = os.path.join(self.tmp_path, 'layers')
        os.makedirs(layers_path, exist_ok=True)
        # The layer configs reference their style file by absolute path, which is only
        # known once the test data directory is known
        for layer_config in Path(self.test_data_path, 'layers').iterdir():
            Path(layers_path, layer_config.name).write_text(
                layer_config.read_text().replace('{test_data_path}', self.test_data_path))

        mapfile_path = os.path.join(self.tmp_path, 'test.map')
        endpoint_config = f"""epsg_code: "EPSG:4326"
layer_config_source: "{layers_path}"
mapserver:
  redirect_endpoint: "{self.tmp_path}/mapserver"
  mapfile_header: "{self.test_data_path}/test.header"
  mapfile_location: "{mapfile_path}"
  source_wmts_gc_uri: "http://127.0.0.1:{self.gc_port}/wmts_gc.xml"
"""
        endpoint_config_path = os.path.join(self.tmp_path, 'endpoint.yaml')
        Path(endpoint_config_path).write_text(endpoint_config)

        # oe2_wms_configure.py has to run from the directory holding its mapfile template
        result = subprocess.run(['python3', WMS_CONFIGURE, endpoint_config_path],
                                cwd=WMS_SERVICE_DIR, capture_output=True, universal_newlines=True)
        output = result.stdout + result.stderr
        if DEBUG:
            print(output)
        self.assertTrue(
            os.path.exists(mapfile_path),
            f'oe2_wms_configure.py did not generate a mapfile. Output:\n{output}')
        return Path(mapfile_path).read_text()

    def get_layer_block(self, layer_name):
        """Returns the LAYER block of the generated mapfile for the given layer."""
        # Each generated layer starts at a LAYER on its own line, so splitting on that gives
        # one chunk per layer without having to match up the nested END keywords
        for block in self.mapfile.split('\nLAYER\n')[1:]:
            if f'NAME    "{layer_name}"' in block:
                return block
        self.fail(f'Layer {layer_name} is missing from the generated mapfile:\n{self.mapfile}')

    def get_data_value(self, layer_name):
        """Returns the value of the DATA directive for the given layer."""
        block = self.get_layer_block(layer_name)
        match = re.search(r"DATA\s+'(.*)'", block)
        self.assertIsNotNone(match, f'Layer {layer_name} has no DATA directive:\n{block}')
        return match.group(1)

    def test_static_vector_data_path_is_used_as_configured(self):
        """
        1. A shapefile config whose data_file_uri names a .shp outright is static, so the
        generated DATA must be that path -- not that path with the time service's
        PREFIX/SHAPEFILE runtime substitutions appended to it.
        """
        data = self.get_data_value('static_vector_test')
        self.assertEqual(
            data, f'{SHAPEFILE_DIR}/epsg4326/static_vector_test/static_vector_test.shp',
            'DATA for a static vector layer does not match its configured data_file_uri')

    def test_static_vector_has_no_shapefile_substitutions(self):
        """
        2. A static vector layer has no date to resolve, so neither its DATA nor its
        VALIDATION block should mention the PREFIX/SHAPEFILE runtime substitutions.
        """
        block = self.get_layer_block('static_vector_test')
        for substitution in ('%static_vector_test_PREFIX%', '%static_vector_test_SHAPEFILE%',
                             '"static_vector_test_PREFIX"', '"static_vector_test_SHAPEFILE"'):
            self.assertNotIn(
                substitution, block,
                f'Static vector layer unexpectedly uses {substitution}:\n{block}')

    def test_temporal_vector_keeps_shapefile_substitutions(self):
        """
        3. A shapefile config whose data_file_uri is a directory still needs the WMS time
        service to fill in the dated prefix and filename for each request.
        """
        data = self.get_data_value('temporal_vector_test')
        self.assertEqual(
            data,
            f'{SHAPEFILE_DIR}/epsg4326/%temporal_vector_test_PREFIX%%temporal_vector_test_SHAPEFILE%.shp',
            'DATA for a temporal vector layer lost its PREFIX/SHAPEFILE substitutions')

        block = self.get_layer_block('temporal_vector_test')
        for validation in ('"temporal_vector_test_PREFIX"', '"temporal_vector_test_SHAPEFILE"'):
            self.assertIn(
                validation, block,
                f'Temporal vector layer is missing the {validation} VALIDATION entry:\n{block}')

    def test_no_unsubstituted_template_placeholders(self):
        """
        4. Every placeholder in the mapfile templates must be filled in -- a static layer
        used to be left with a literal "{default}" as its default_time.
        """
        for placeholder in ('{default}', '{shapefile_validation}', '{periods}'):
            self.assertNotIn(
                placeholder, self.mapfile,
                f'Generated mapfile still contains the {placeholder} placeholder')

    def test_default_time_is_not_inherited_from_previous_layer(self):
        """
        5. default_time is per-layer: a static layer that follows temporal ones in the
        source GetCapabilities must not pick up a temporal layer's default date.
        """
        self.assertIn('"default_time"          "2021-07-03"',
                      self.get_layer_block('temporal_vector_test'),
                      'Temporal vector layer does not use its own default date')
        self.assertIn('"default_time"          "2016-03-05"',
                      self.get_layer_block('temporal_raster_test'),
                      'Temporal raster layer does not use its own default date')
        for layer_name in ('static_vector_test', 'static_raster_test'):
            block = self.get_layer_block(layer_name)
            self.assertIn('"default_time"          "default"', block,
                          f'Static layer {layer_name} did not get "default" as its default_time')
            for stale_date in ('2021-07-03', '2016-03-05'):
                self.assertNotIn(
                    stale_date, block,
                    f'Static layer {layer_name} inherited {stale_date} from an earlier layer')

    def test_static_layers_have_no_time_dimension(self):
        """
        6. Static raster layers must not advertise a WMS time dimension. (Vector layers
        never get one -- their dates are resolved by the WMS time service instead.)
        """
        self.assertNotIn('wms_timeextent', self.get_layer_block('static_raster_test'),
                         'Static raster layer advertises a time extent')
        self.assertIn('"wms_timeextent" "2016-03-05/2016-03-05/P1D"',
                      self.get_layer_block('temporal_raster_test'),
                      'Temporal raster layer is missing its time extent')


if __name__ == '__main__':
    # Parse options before running tests
    parser = OptionParser()
    parser.add_option(
        '-o',
        '--output',
        action='store',
        type='string',
        dest='outfile',
        default='test_wms_configure_results.xml',
        help='Specify XML output file (default is test_wms_configure_results.xml')
    parser.add_option(
        '-d',
        '--debug',
        action='store_true',
        dest='debug',
        help='Display verbose debugging messages')
    (options, args) = parser.parse_args()

    DEBUG = options.debug

    # Have to delete the arguments as they confuse unittest
    del sys.argv[1:]

    with open(options.outfile, 'wb') as f:
        print('\nStoring test results in "{0}"'.format(options.outfile))
        unittest.main(testRunner=xmlrunner.XMLTestRunner(output=f))
