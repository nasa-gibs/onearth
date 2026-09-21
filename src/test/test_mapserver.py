#!/usr/bin/env python3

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

#
# Tests for WMS/WFS
#

import os
import sys
import unittest
import random
import xmlrunner
import xml.dom.minidom
from shutil import rmtree, copy
from optparse import OptionParser
import urllib.request, urllib.error
import datetime
import json
import html
from xml.etree import cElementTree as ElementTree
from pathlib import Path

from oe_test_utils import check_tile_request, restart_apache, check_response_code, test_snap_request, file_text_replace, make_dir_tree, run_command, get_url, XmlDictConfig, check_dicts, check_wmts_error

DEBUG = False

class TestMapserver(unittest.TestCase):

    # SETUP

    @classmethod
    def setUpClass(self):
        # Get the path of the test data -- we assume that the script is in the parent dir of the data dir
        testdata_path = os.path.join(os.getcwd(), 'mapserver_test_data')

    def test_request_wms_no_time_jpg(self):
        """
        1. Request current (no time) JPEG via WMS
        All the tile tests follow this template.
        """
        # Reference MD5 hash value -- the one that we're testing against
        ref_hash = '23ccf2a8871a261eeafb01136bddb7a8'

        # The URL of the tile to be requested
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fjpeg&TRANSPARENT=true&LAYERS=test_static_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270'

        # Debug message (if DEBUG is set)
        if DEBUG:
            print('\nTesting: Request current (no TIME) JPG via WMS')
            print('URL: ' + req_url)

        # Downloads the tile and checks it against the reference hash.
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Current (no TIME) WMS JPG Request does not match what\'s expected. URL: ' + req_url)

    def test_request_wms_no_time_png(self):
        """
        2. Request current (no time) PNG via WMS
        """
        ref_hash = '0e7b649748f0afd9b78fc3aa02fa2b95'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_static_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270'
        if DEBUG:
            print('\nTesting: Request current (no TIME) PNG via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Current (no TIME) WMS PNG Request does not match what\'s expected. URL: ' + req_url)
    
    def test_request_wms_default_time_jpg(self):
        """
        3. Request current (time=default) JPEG tile via WMS
        """
        ref_hash = '23ccf2a8871a261eeafb01136bddb7a8'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fjpeg&TRANSPARENT=true&LAYERS=test_static_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=default'
        if DEBUG:
            print('\nTesting: Request current (time=default) JPEG tile via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Request current (time=default) JPEG tile via WMS does not match what\'s expected. URL: ' + req_url)    

    def test_request_wms_default_time_png(self):
        """
        4. Request current (time=default) PNG tile via WMS
        """
        ref_hash = '0e7b649748f0afd9b78fc3aa02fa2b95'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_static_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=default'
        if DEBUG:
            print('\nTesting: Request current (time=default) PNG tile via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Request current (time=default) PNG tile via WMS does not match what\'s expected. URL: ' + req_url)

    def test_request_wms_date_layer(self):
        """
        5. Request tile with date from "year" layer via WMS
        """
        ref_hash = '02a8c63f01acf646ab8b982f590801a2'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_weekly_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&time=2012-02-22'
        if DEBUG:
            print('\nTesting: Request tile with date from "year" layer via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS date request from "year" layer does not match what\'s expected. URL: ' + req_url)
    
    def test_request_wms_date_range_layer(self):
        """
        6. Request tile with date using a date range via WMS
        """
        ref_hash = '02a8c63f01acf646ab8b982f590801a2'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_weekly_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&time=2012-02-22/2012-02-25'
        if DEBUG:
            print('\nTesting: Request tile with using a date range via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS date request using a date range does not match what\'s expected. URL: ' + req_url)

    def test_request_wms_date_range__interval_layer(self):
        """
        7. Request tile with date using a date range including an interval via WMS
        """
        ref_hash = '02a8c63f01acf646ab8b982f590801a2'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_weekly_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&time=2012-02-22/2012-02-25/P1D'
        if DEBUG:
            print('\nTesting: Request tile with using a date range via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS date request using a date range with an interval does not match what\'s expected. URL: ' + req_url)
    
    def test_request_wms_date_url_encoded_layer(self):
        """
        8. Request tile with date using a URL-encoded date range via WMS
        """
        ref_hash = '02a8c63f01acf646ab8b982f590801a2'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_weekly_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&time=2012-02-22T00%3A00%3A00Z%2F2012-02-25T00%3A00%3A00Z'
        if DEBUG:
            print('\nTesting: Request tile with using a URL-encded date range via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS date request using a URL-encded date range does not match what\'s expected. URL: ' + req_url)

    def test_wms_get_capabilities_1_1_1(self):
        """
        9. Request WMS GetCapabilities 1.1.1
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetCapabilities'
        if DEBUG:
            print('\nTesting WMS GetCapablities 1.1.1')
            print('URL: ' + req_url)
        response = get_url(req_url)

        # Check if the response is valid XML
        try:
            result = response.read()
            XMLroot = ElementTree.XML(result)
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False
        self.assertTrue(xml_check, 'WMS GetCapabilities 1.1.1 response is not a valid XML file. URL: ' + req_url)

        refXMLtree = ElementTree.parse(os.path.join(os.getcwd(), 'mapserver_test_data/GetCapabilities.1.1.1.xml'))
        refXMLroot = refXMLtree.getroot()
        refXMLdict = XmlDictConfig(refXMLroot)

        check_result = check_dicts(XMLdict, refXMLdict)
        self.assertTrue(check_result, 'WMS Get GetCapabilities 1.1.1 Request does not match what\'s expected. URL: ' + req_url)
        
    def test_wms_get_capabilities_1_3_0(self):
        """
        10. Request WMS GetCapabilities 1.3.0
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetCapabilities'
        if DEBUG:
            print('\nTesting WMS GetCapablities 1.3.0')
            print('URL: ' + req_url)
        response = get_url(req_url)

        # Check if the response is valid XML
        try:
            result = response.read()
            XMLroot = ElementTree.XML(result)
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False

        self.assertTrue(xml_check, 'WMS GetCapabilities 1.3.0 response is not a valid XML file. URL: ' + req_url)

        refXMLtree = ElementTree.parse(os.path.join(os.getcwd(), 'mapserver_test_data/GetCapabilities.1.3.0.xml'))
        refXMLroot = refXMLtree.getroot()
        refXMLdict = XmlDictConfig(refXMLroot)

        check_result = check_dicts(XMLdict, refXMLdict)
        self.assertTrue(check_result, 'WMS Get GetCapabilities Request 1.3.0 does not match what\'s expected. URL: ' + req_url)

    def test_wfs_get_capabilities_2_0_0(self):
        """
        11. Request WFS GetCapabilities 2.0.0
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetCapabilities'
        if DEBUG:
            print('\nTesting WFS GetCapablities 2.0.0')
            print('URL: ' + req_url)
        response = get_url(req_url)

        # Check if the response is valid XML
        try:
            result = response.read()
            XMLroot = ElementTree.XML(result)
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False
        self.assertTrue(xml_check, 'WMS GetCapabilities 2.0.0 response is not a valid XML file. URL: ' + req_url)

        refXMLtree = ElementTree.parse(os.path.join(os.getcwd(), 'mapserver_test_data/GetCapabilities.2.0.0.xml'))
        refXMLroot = refXMLtree.getroot()
        refXMLdict = XmlDictConfig(refXMLroot)

        check_result = check_dicts(XMLdict, refXMLdict)
        self.assertTrue(check_result, 'WFS Get GetCapabilities Request 2.0.0 does not match what\'s expected. URL: ' + req_url)
    
    def test_wms_get_capabilities_version_error(self):
        """
        12. Request an invalid GetCapabilities version
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=3.0.0&REQUEST=GetCapabilities'
        if DEBUG:
            print('\nTesting WMS GetCapablities request with invalid version')
            print('URL: ' + req_url)

        try:
            response = urllib.request.urlopen(req_url)
            self.fail("Requesting an invalid WMS GetCapabilities version unexpectedly succeeded instead of returning a 404 error.\nReturned response:\n{}".format(response.read().decode()))
        except urllib.error.HTTPError as err:
            self.assertTrue(err.code == 404, 'Requesting WMS GetCapabilities with an invalid version number returned a {} error rather than a 404 error. URL:'.format(err.code) + req_url)

    def test_wfs_get_capabilities_version_error(self):
        """
        13. Request an invalid GetCapabilities version
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WFS&VERSION=3.0.0&REQUEST=GetCapabilities'
        if DEBUG:
            print('\nTesting WFS GetCapablities request with invalid version')
            print('URL: ' + req_url)

        try:
            response = urllib.request.urlopen(req_url)
            self.fail("Requesting an invalid WFS GetCapabilities version unexpectedly succeeded instead of returning a 404 error.\nReturned response:\n{}".format(response.read().decode()))
        except urllib.error.HTTPError as err:
            self.assertTrue(err.code == 404, 'Requesting WFS GetCapabilities with an invalid version number returned a {} error rather than a 404 error. URL:'.format(err.code) + req_url)

    def test_request_wms_layer_error(self):
        """
        14. Request erroneous layer via WMS
        """
        ref_hash = 'cfbe0fe497a8b9278a21d36e7dac8704'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=blah&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270'
        if DEBUG:
            print('\nTesting: Request erroneous layer via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Request erroneous layer via WMS does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_datetime_with_regular_time(self):
        """
        15. Request tile with date and time (sub-daily) and another layer with YYYY-MM-DD time via WMS
        """
        ref_hash = '3496e2b5186841e619b507951d067616'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_weekly_jpg,test_legacy_subdaily_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2012-02-29T12:00:00Z&SLD_BODY=%3CStyledLayerDescriptor%20xmlns%3Asld%3D%22http%3A%2F%2Fwww.opengis.net%2Fsld%22%20version%3D%221.0.0%22%20xsi%3AschemaLocation%3D%22http%3A%2F%2Fwww.opengis.net%2Fsld%20http%3A%2F%2Fschemas.opengis.net%2Fsld%2F1.0.0%2FStyledLayerDescriptor.xsd%22%20xmlns%3Axsi%3D%22http%3A%2F%2Fwww.w3.org%2F2001%2FXMLSchema-instance%22%20xmlns%3Aogc%3D%22http%3A%2F%2Fwww.opengis.net%2Fogc%22%20xmlns%3Agml%3D%22http%3A%2F%2Fwww.opengis.net%2Fgml%22%3E%3CNamedLayer%3E%3CName%3Etest_legacy_subdaily_jpg%3C%2FName%3E%3CUserStyle%3E%3CFeatureTypeStyle%3E%3CRule%3E%3CRasterSymbolizer%3E%3COpacity%3E0.5%3C%2FOpacity%3E%3C%2FRasterSymbolizer%3E%3C%2FRule%3E%3C%2FFeatureTypeStyle%3E%3C%2FUserStyle%3E%3C%2FNamedLayer%3E%3C%2FStyledLayerDescriptor%3E'
        if DEBUG:
            print('\nTesting: Request tile with date and time (sub-daily) and another layer with YYYY-MM-DD time via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS tile with date and time (sub-daily) and another layer with YYYY-MM-DD time does not match what\'s expected. URL: ' + req_url)
    
    def test_request_wms_with_milliseconds(self):
        """
        16. Request tile with date and time (sub-daily) and milliseconds. The milliseconds should be ignored
        """
        ref_hash = 'c31d4c82d5fc150339417a2a3f517b9d'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_legacy_subdaily_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2012-02-29T12:00:00.000Z'
        if DEBUG:
            print('\nTesting: Request tile with date and time (sub-daily) and milliseconds via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS tile with date and time (sub-daily) and milliseconds does not match what\'s expected. URL: ' + req_url)

    def test_request_wms_datesnap(self):
        """
        17. Request tile with multi-day period and snap to available date via WMS
        """
        ref_hash = 'ff53e39a5bd66b716046cb6301f9c5e1'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=snap_test_3a&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2015-01-15'
        if DEBUG:
            print('\nTesting: Request tile with multi-day period and snap to available date via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS tile with multi-day period and snap to available date does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_datesnap_multilayer(self):
        """
        18. Request multiple layers with multi-day period and snap to available date via WMS
        """
        ref_hash = '6e64a651398ddece438dd60ecbf6f2ac'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=snap_test_3a,snap_test_3b&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2015-12-15&SLD_BODY=%3CStyledLayerDescriptor%20xmlns%3Asld%3D%22http%3A%2F%2Fwww.opengis.net%2Fsld%22%20version%3D%221.0.0%22%20xsi%3AschemaLocation%3D%22http%3A%2F%2Fwww.opengis.net%2Fsld%20http%3A%2F%2Fschemas.opengis.net%2Fsld%2F1.0.0%2FStyledLayerDescriptor.xsd%22%20xmlns%3Axsi%3D%22http%3A%2F%2Fwww.w3.org%2F2001%2FXMLSchema-instance%22%20xmlns%3Aogc%3D%22http%3A%2F%2Fwww.opengis.net%2Fogc%22%20xmlns%3Agml%3D%22http%3A%2F%2Fwww.opengis.net%2Fgml%22%3E%3CNamedLayer%3E%3CName%3Esnap_test_3b%3C%2FName%3E%3CUserStyle%3E%3CFeatureTypeStyle%3E%3CRule%3E%3CRasterSymbolizer%3E%3COpacity%3E0.5%3C%2FOpacity%3E%3C%2FRasterSymbolizer%3E%3C%2FRule%3E%3C%2FFeatureTypeStyle%3E%3C%2FUserStyle%3E%3C%2FNamedLayer%3E%3C%2FStyledLayerDescriptor%3E'
        if DEBUG:
            print('\nTesting: Request  multiple layers with multi-day period and snap to available date via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS multiple layers with multi-day period and snap to available date does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_datesnap_outofrange(self):
        """
        19. Request multiple layers with multi-day period and snap to date that is out of range via WMS
        """
        ref_hash = '3f935e491dc208f39c6a34b1db9caa65'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=snap_test_3a,snap_test_3b&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2016-04-02'
        if DEBUG:
            print('\nTesting: Request  multiple layers with multi-day period and snap to date that is out of range via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS multiple layers with multi-day period and snap to date that is out of range does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_datesnap_some_layers_outofrange(self):
        """
        20. Request multiple layers with multi-day period and snap to date that is out of range for one of the layers via WMS
        """
        ref_hash = 'c8961a3196c67c88d926a822c22de038'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=snap_test_3a,snap_test_3b&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2016-03-02'
        if DEBUG:
            print('\nTesting: Request  multiple layers with multi-day period and snap to date that is out of range for one of the layers via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS multiple layers with multi-day period and snap to date that is out of range for one of the layers does not match what\'s expected. URL: ' + req_url)
        
    # Waiting for "GITC-1327 Validate WMS time format" to be implemented. 
#     def test_request_wms_baddateformat(self):
#         """
#         21. Request multiple layers with bad date format via WMS
#         """
#         ref_hash = 'c8f9d083f85fca56a7c0539fc5813793'
#         req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=snap_test_3a,snap_test_3b&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2016-03'
#         if DEBUG:
#             print('\nTesting: Request multiple layers bad date format via WMS')
#             print('URL: ' + req_url)
#         check_result = check_wmts_error(req_url, 400, ref_hash)
#         self.assertTrue(check_result, 'WMS multiple layers bad date format does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_reprojection(self):
        """
        22. Request layer with date and reproject from EPSG:4326 to EPSG:3857 via WMS
        """
        ref_hash = '2864009b4c3219f84fbb31f80b5027cb'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_weekly_jpg&CRS=EPSG%3A3857&STYLES=&WIDTH=1280&HEIGHT=1280&BBOX=-20037508.34,-20037508.34,20037508.34,20037508.34&time=2012-02-22'
        if DEBUG:
            print('\nTesting: Request layer with date and reproject from EPSG:4326 to EPSG:3857')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS request layer with date and reproject from EPSG:4326 to EPSG:3857 does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_reprojection_multilayer(self):
        """
        23. Request multiple layers and reproject from EPSG:4326 to EPSG:3857 via WMS
        """
        ref_hash = 'b1f72423421f6a7c278a26a998b633df'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_static_jpg,snap_test_3a,snap_test_3b&CRS=EPSG:3857&STYLES=&WIDTH=1280&HEIGHT=1280&BBOX=-20037508.34,-20037508.34,20037508.34,20037508.34&TIME=2015-01-01&SLD_BODY=%3CStyledLayerDescriptor%20xmlns%3Asld%3D%22http%3A%2F%2Fwww.opengis.net%2Fsld%22%20version%3D%221.0.0%22%20xsi%3AschemaLocation%3D%22http%3A%2F%2Fwww.opengis.net%2Fsld%20http%3A%2F%2Fschemas.opengis.net%2Fsld%2F1.0.0%2FStyledLayerDescriptor.xsd%22%20xmlns%3Axsi%3D%22http%3A%2F%2Fwww.w3.org%2F2001%2FXMLSchema-instance%22%20xmlns%3Aogc%3D%22http%3A%2F%2Fwww.opengis.net%2Fogc%22%20xmlns%3Agml%3D%22http%3A%2F%2Fwww.opengis.net%2Fgml%22%3E%3CNamedLayer%3E%3CName%3Esnap_test_3a%3C%2FName%3E%3CUserStyle%3E%3CFeatureTypeStyle%3E%3CRule%3E%3CRasterSymbolizer%3E%3COpacity%3E0.5%3C%2FOpacity%3E%3C%2FRasterSymbolizer%3E%3C%2FRule%3E%3C%2FFeatureTypeStyle%3E%3C%2FUserStyle%3E%3C%2FNamedLayer%3E%3CNamedLayer%3E%3CName%3Esnap_test_3b%3C%2FName%3E%3CUserStyle%3E%3CFeatureTypeStyle%3E%3CRule%3E%3CRasterSymbolizer%3E%3COpacity%3E0.5%3C%2FOpacity%3E%3C%2FRasterSymbolizer%3E%3C%2FRule%3E%3C%2FFeatureTypeStyle%3E%3C%2FUserStyle%3E%3C%2FNamedLayer%3E%3C%2FStyledLayerDescriptor%3E'
        if DEBUG:
            print('\nTesting: Request multiple layers and reproject from EPSG:4326 to EPSG:3857 via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS multiple layers and reproject from EPSG:4326 to EPSG:3857 does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_subdaily_timesnap(self):
        """
        24. Request tile with time (sub-daily) and snap to available date time via WMS
        """
        ref_hash = 'c31d4c82d5fc150339417a2a3f517b9d'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_legacy_subdaily_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2012-02-29T12:00:00Z'
        if DEBUG:
            print('\nTesting: Request tile with date and time (sub-daily) and another layer with YYYY-MM-DD time via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS tile with date and time (sub-daily) and another layer with YYYY-MM-DD time does not match what\'s expected. URL: ' + req_url)
        
    # KML contains unique identifiers    
#     def test_request_wms_kmz(self):
#         """
#         xx. Request current (no time) KMZ via WMS
#         """
#         ref_hash = '91445bf3909302f0593bf514bce1d523'
#         req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=application/vnd.google-earth.kmz&TRANSPARENT=true&LAYERS=test_static_jpg&CRS=EPSG:4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270'
#         if DEBUG:
#             print('\nTesting: Request current (no time) KMZ via WMS')
#             print('URL: ' + req_url)
#         check_result = check_tile_request(req_url, ref_hash)
#         self.assertTrue(check_result, 'WMS KMZ does not match what\'s expected. URL: ' + req_url)

    def test_request_wms_from_vector(self):
        """
        25. Request image from vector source file with time via WMS
        """
        ref_hash = 'ae9d551739704045a72cfc2daa2a519e'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=Terra_Orbit_Dsc_Dots&CRS=EPSG%3A4326&STYLES=&WIDTH=1024&HEIGHT=512&BBOX=-180,-90,180,90&TIME=2016-03-05'
        if DEBUG:
            print('\nTesting: Request image from vector source file with time via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS request from vector layer does not match what\'s expected. URL: ' + req_url)
 
    def test_request_wfs_geojson(self):
        """
        26. Request GeoJSON from vector source file via WFS
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAME=Terra_Orbit_Dsc_Dots&OUTPUTFORMAT=geojson'
        if DEBUG:
            print('\nTesting: Request GeoJSON from vector source file via WFS')
            print('URL: ' + req_url)
        response = get_url(req_url)
 
        # Check if the response is valid JSON
        try:
            response_str = response.read().decode('utf-8')
            JSONdict = json.loads(response_str)
            JSON_check = True
        except:
            JSON_check = False
        self.assertTrue(JSON_check, 'WFS GeoJSON response is not a valid JSON file. URL: ' + req_url)
 
        with open(os.path.join(os.getcwd(), 'mapserver_test_data/wfs_geojson.txt')) as JSONfile:
            refJSONdict = json.load(JSONfile)
 
        check_result = check_dicts(JSONdict, refJSONdict)
        self.assertTrue(check_result, 'WMS request GeoJSON from vector source file via WFS does not match what\'s expected. URL: ' + req_url)
         
    def test_request_wfs_csv(self):
        """
        27. Request CSV from vector source file via WFS
        """
        ref_hash = 'b9394dd513677772bd10706e23fd5859'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAME=Terra_Orbit_Dsc_Dots&OUTPUTFORMAT=csv'
        if DEBUG:
            print('\nTesting: Request CSV from vector source file via WFS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS request CSV from vector source file via WFS does not match what\'s expected. URL: ' + req_url)
         
    def test_request_wfs_geojson_with_time(self):
        """
        28. Request GeoJSON from vector source file with time via WFS
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAME=Terra_Orbit_Dsc_Dots&OUTPUTFORMAT=geojson&TIME=2016-03-05'
        if DEBUG:
            print('\nTesting: Request GeoJSON from vector source file with time via WFS')
            print('URL: ' + req_url)
        response = get_url(req_url)
 
        # Check if the response is valid JSON
        try:
            response_str = response.read().decode('utf-8')
            JSONdict = json.loads(response_str)
            JSON_check = True
        except:
            JSON_check = False
        self.assertTrue(JSON_check, 'WFS with time GeoJSON response is not a valid JSON file. URL: ' + req_url)
 
        with open(os.path.join(os.getcwd(), 'mapserver_test_data/wfs_geojson_time.txt')) as JSONfile:
            refJSONdict = json.load(JSONfile)
 
        check_result = check_dicts(JSONdict, refJSONdict)
        self.assertTrue(check_result, 'WMS request GeoJSON from vector source file with time via WFS does not match what\'s expected. URL: ' + req_url)
         
    def test_request_wfs_csv_with_time(self):
        """
        29. Request CSV from vector source file with time via WFS
        """
        ref_hash = 'b9394dd513677772bd10706e23fd5859'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAME=Terra_Orbit_Dsc_Dots&OUTPUTFORMAT=csv&TIME=2016-03-05'
        if DEBUG:
            print('\nTesting: Request CSV from vector source file with time via WFS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS request CSV from vector source file with time via WFS does not match what\'s expected. URL: ' + req_url)

    def test_request_wms_baddate(self):
        """
        30. Request multiple layers with bad date via WMS
        """
        ref_hash = '3f935e491dc208f39c6a34b1db9caa65'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=snap_test_3a,snap_test_3b&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2016-11-31'
        if DEBUG:
            print('\nTesting: Request multiple layers bad date via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS multiple layers bad date does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_badtime(self):
        """
        31. Request multiple layers with bad time via WMS
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=snap_test_3a,snap_test_3b&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2016-03-02T23:30:99Z'
        if DEBUG:
            print('\nTesting: Request multiple layers bad time via WMS')
            print('URL: ' + req_url)
        response = get_url(req_url)

        # Check that we got HTTP 400 for bad time parameter
        self.assertEqual(response.code, 400, 'Expected HTTP 400 for bad time parameter, got {}. URL: {}'.format(response.code, req_url))

        # Check if the response is valid XML
        try:
            XMLroot = ElementTree.XML(response.read())
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False

        self.assertTrue(xml_check, 'TIME format check failure response is not valid XML. URL: ' + req_url)

        check_result = False
        for key, value in XMLdict.items():
            if str(value) == '{\'exceptionCode\': \'InvalidParameterValue\', \'locator\': \'TIME\'}':
                check_result = True

        self.assertTrue(check_result, 'WMS multiple layers bad time does not match what\'s expected. URL: ' + req_url)
    
    # Waiting for "GITC-1327 Validate WMS time format" to be implemented. 
#     def test_request_wms_badtimeformat(self):
#         """
#         32. Request multiple layers with bad time format via WMS
#         """
#         ref_hash = 'c8f9d083f85fca56a7c0539fc5813793'
#         req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=snap_test_3a,snap_test_3b&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2016-03-02T23:30:59'
#         if DEBUG:
#             print('\nTesting: Request multiple layers bad time format via WMS')
#             print('URL: ' + req_url)
# 
#         check_result = check_wmts_error(req_url, 400, ref_hash)
#         self.assertTrue(check_result, 'WMS multiple layers bad time format does not match what\'s expected. URL: ' + req_url)
        
    def test_request_wms_no_layer_error(self):
        """
        33. Request missing layers via WMS
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270'
        if DEBUG:
            print('\nTesting: Request missing layers via WMS')
            print('URL: ' + req_url)
        
        response = get_url(req_url).read()

        # Check if the response is valid XML
        try:
            XMLroot = ElementTree.XML(response)
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False
        self.assertTrue(xml_check, 'Response is not a valid XML file. URL: ' + req_url)

        # Check if the response matches the expected response
        decodedResponse = html.unescape(response.decode('utf-8'))
        with open(os.path.join(os.getcwd(), 'mapserver_test_data/MissingLayerResponse.xml')) as f:
            expectedResponse = f.read()

        self.assertTrue(decodedResponse == expectedResponse,
                        'The response for requesting a missing layer does not match what\'s expected. Received reponse:\n{}'.format(decodedResponse))
        
    def test_request_wms_multilayer(self):
        """
        34. Request multiple layers in one request with no time
        """
        ref_hash = 'ac98e071fba9837e15fedced44a60374'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_static_jpg,snap_test_3b&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&SLD_BODY=%3CStyledLayerDescriptor%20xmlns%3Asld%3D%22http%3A%2F%2Fwww.opengis.net%2Fsld%22%20version%3D%221.0.0%22%20xsi%3AschemaLocation%3D%22http%3A%2F%2Fwww.opengis.net%2Fsld%20http%3A%2F%2Fschemas.opengis.net%2Fsld%2F1.0.0%2FStyledLayerDescriptor.xsd%22%20xmlns%3Axsi%3D%22http%3A%2F%2Fwww.w3.org%2F2001%2FXMLSchema-instance%22%20xmlns%3Aogc%3D%22http%3A%2F%2Fwww.opengis.net%2Fogc%22%20xmlns%3Agml%3D%22http%3A%2F%2Fwww.opengis.net%2Fgml%22%3E%3CNamedLayer%3E%3CName%3Esnap_test_3b%3C%2FName%3E%3CUserStyle%3E%3CFeatureTypeStyle%3E%3CRule%3E%3CRasterSymbolizer%3E%3COpacity%3E0.5%3C%2FOpacity%3E%3C%2FRasterSymbolizer%3E%3C%2FRule%3E%3C%2FFeatureTypeStyle%3E%3C%2FUserStyle%3E%3C%2FNamedLayer%3E%3C%2FStyledLayerDescriptor%3E'
        if DEBUG:
            print('\nTesting: Request multiple layers in one request with no time via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS multiple layers with no time does not match what\'s expected. URL: ' + req_url)
       
    def test_request_wms_getlegendgraphic(self):
        """
        35. Test GetLegendGraphic request
        """
        ref_hash = '8061189f2f7ec0d9255a6370c20d056a'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=getlegendGRAPHIC&layer=Terra_Orbit_Dsc_Dots&FORMAT=image/png&SLD_VERSION=1.1.0'
        if DEBUG:
            print('\nTesting: Request WMS GetLegendGraphic')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS GetLegendGraphic does not match what\'s expected. URL: ' + req_url)

    def test_request_group_layer(self):
        """
        36. Test requesting an OrbitTracks group layer to verify that both its underlying
            "Points" layer and "Lines" layer are included.
        """
        ref_hash = 'd98016b8f38b0b02414e67292b7a660d'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=OrbitTracks_Aqua_Descending&CRS=EPSG%3A4326&STYLES=&WIDTH=1024&HEIGHT=512&BBOX=-180,-90,180,90&TIME=default'
        if DEBUG:
            print('\nTesting: Request group layer')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Group layer does not match what\'s expected. URL: ' + req_url)

    def test_wms_status(self):
        """
        37. Tests the request used in the "/wms/status" endpoint in the OnEarth Demo.
            Requests a raster layer and a vector layer together.
        """
        ref_hash = 'db56a57c1ce987bd0786b4e6884eb872'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image/jpeg&TRANSPARENT=true&LAYERS=Raster_Status,Vector_Status&CRS=EPSG:3857&STYLES=&WIDTH=256&HEIGHT=256&BBOX=-20037508.34,-20037508.34,20037508.34,20037508.34'
        if DEBUG:
            print('\nTesting: Request /wms/status')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, '/wms/status layers request result does not match expected. URL: ' + req_url)

    def test_wms_no_wmscgi(self):
        """
        38. Tests requesting an image with a request that omits "wms.cgi".
            The URL should be rewritten by a mod_rewrite rule via oe2_wms.conf to include "wms.cgi".
        """
        ref_hash = 'db56a57c1ce987bd0786b4e6884eb872'
        req_url = 'http://localhost/wms/test/?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image/jpeg&TRANSPARENT=true&LAYERS=Raster_Status,Vector_Status&CRS=EPSG:3857&STYLES=&WIDTH=256&HEIGHT=256&BBOX=-20037508.34,-20037508.34,20037508.34,20037508.34'
        if DEBUG:
            print('\nTesting: Perform WMS request using a URL that lacks \"wms.cgi\"')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'WMS request without \"wms.cgi\" result does not match expected. URL: ' + req_url)    

    def test_wms_getlegendgraphic_with_wmscgi(self):
        """
        39. Tests requesting a legend using a GetLegendGraphic request that includes "wms.cgi".
        """
        ref_hash = '7f3b48cb3fd107712b2d0cd4512a2ec5'
        req_url = 'http://localhost/wms/test/wms.cgi?version=1.3.0&service=WMS&request=GetLegendGraphic&sld_version=1.1.0&layer=OrbitTracks_Aqua_Descending&format=image/png&STYLE=default'
        if DEBUG:
            print('\nTesting: Perform GetLegendGraphic request using a URL including \"wms.cgi\"')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'GetLegendGraphic request with \"wms.cgi\" result does not match expected. URL: ' + req_url)

    def test_wms_getlegendgraphic_no_wmscgi(self):
        """
        40. Tests requesting a legend using a GetLegendGraphic request that omits "wms.cgi".
            The URL should be rewritten by a mod_rewrite rule via oe2_wms.conf to include "wms.cgi".
        """
        ref_hash = '7f3b48cb3fd107712b2d0cd4512a2ec5'
        req_url = 'http://localhost/wms/test/?version=1.3.0&service=WMS&request=GetLegendGraphic&sld_version=1.1.0&layer=OrbitTracks_Aqua_Descending&format=image/png&STYLE=default'
        if DEBUG:
            print('\nTesting: Perform GetLegendGraphic request using a URL that lacks \"wms.cgi\"')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'GetLegendGraphic request without \"wms.cgi\" result does not match expected. URL: ' + req_url)        

    def test_request_missing_shapefile(self):
        """
        41. Test requesting a vector layer for which the shapefile pointed to by the path in the mapfile doesn't exist.
            This test ensures that the internal directory path doesn't get printed by the msShapefileOpen() error that occurs.
        """
        
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=Layer_Missing_Shapefile&CRS=EPSG%3A4326&STYLES=&WIDTH=1024&HEIGHT=512&BBOX=-180,-90,180,90&TIME=default'
        if DEBUG:
            print('\nTesting: Missing Shapefile')
            print('URL: ' + req_url)

        response = get_url(req_url).read()

        # Check if the response is valid XML
        try:
            XMLroot = ElementTree.XML(response)
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False
        self.assertTrue(xml_check, 'Response is not a valid XML file. URL: ' + req_url)

        # Check if the response matches the expected response
        decodedResponse = html.unescape(response.decode('utf-8'))
        with open(os.path.join(os.getcwd(), 'mapserver_test_data/MissingShapefileResponse.xml')) as f:
            expectedResponse = f.read()

        self.assertTrue(decodedResponse == expectedResponse,
                        'The response for requesting a layer with a missing shapefile does not match what\'s expected. Received reponse:\n{}'.format(decodedResponse))

    def test_request_zenjpeg_convert_jpeg(self):
        """
        42. Test requesting a ZenJPEG layer JPEG
        """
        ref_hash = '08bd20412d1d9470c1b245a7439470c9'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fjpeg&TRANSPARENT=true&LAYERS=test_zenjpeg&CRS=EPSG%3A4326&STYLES=&WIDTH=1024&HEIGHT=1024&BBOX=-90,-180,90,180&TIME=2012-02-22'
        if DEBUG:
            print('\nTesting: Request ZenJPEG-sourced PNG layer as a JPEG via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'ZenJPEG layer does not match what\'s expected. URL: ' + req_url)
    
    def test_request_zenjpeg_convert_png(self):
        """
        43. Test requesting a ZenJPEG layer PNG
        """
        ref_hash = 'b31be35fa699dccabd77e779e6376618'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_zenjpeg&CRS=EPSG%3A4326&STYLES=&WIDTH=1024&HEIGHT=1024&BBOX=-90,-180,90,180&TIME=2012-02-22'
        if DEBUG:
            print('\nTesting: Request ZenJPEG-sourced PNG layer as a PNG via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'ZenJPEG layer does not match what\'s expected. URL: ' + req_url)

    def test_request_zenjpeg_convert_multilayer_png(self):
        """
        44. Test requesting a ZenJPEG layer and another layer as a PNG
        """
        ref_hash = '4ec831dfd07026c7765262daa9f8d70c'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=false&LAYERS=test_static_jpg,test_zenjpeg&CRS=EPSG%3A4326&STYLES=&WIDTH=2048&HEIGHT=1024&BBOX=-90,-180,90,180&TIME=2012-02-22'
        if DEBUG:
            print('\nTesting: Request ZenJPEG PNG layer and an underlying layer via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Image containing ZenJPEG layer and underlying layer does not match what\'s expected. URL: ' + req_url)

    def test_request_zenjpeg_source_jpeg(self):
        """
        45. Test requesting a ZenJPEG source layer JPEG
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fjpeg&TRANSPARENT=true&LAYERS=test_zenjpeg_ZENJPEG&CRS=EPSG%3A4326&STYLES=&WIDTH=1024&HEIGHT=1024&BBOX=-90,-180,90,180&TIME=2012-02-22'
        
        if DEBUG:
            print('\nTesting: ZenJPEG Source Layer')
            print('URL: ' + req_url)

        # Check if the response is valid XML
        response = get_url(req_url).read()
        try:
            XMLroot = ElementTree.XML(response)
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False
        self.assertTrue(xml_check, 'Response is not a valid XML file. URL: ' + req_url)

        # Check if the response matches the expected response
        decodedResponse = html.unescape(response.decode('utf-8'))
        with open(os.path.join(os.getcwd(), 'mapserver_test_data/MissingLayerResponse.xml')) as f:
            expectedResponse = f.read()

        self.assertTrue(decodedResponse == expectedResponse,
                        'The response for requesting a ZenJPEG source layer does not match what\'s expected. Received reponse:\n{}'.format(decodedResponse))

    def test_request_brunsli_zenjpeg_convert_png(self):
        """
        43. Test requesting a Brunsli-ZenJPEG layer PNG
        """
        ref_hash = 'b31be35fa699dccabd77e779e6376618'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image%2Fpng&TRANSPARENT=true&LAYERS=test_brunsli_zenjpeg&CRS=EPSG%3A4326&STYLES=&WIDTH=1024&HEIGHT=1024&BBOX=-90,-180,90,180&TIME=2012-02-22'
        if DEBUG:
            print('\nTesting: Request ZenJPEG-sourced PNG layer as a PNG via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Brunsli-ZenJPEG layer does not match what\'s expected. URL: ' + req_url)

    def test_request_invalid_getmap_format(self):
        """
        46. Test a GetMap request using an invalid format.
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=cr2&TRANSPARENT=true&LAYERS=test_legacy_subdaily_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH=1536&HEIGHT=636&BBOX=-111.796875%2C-270%2C111.796875%2C270&TIME=2012-02-29T12:00:00Z'
        if DEBUG:
            print('\nTesting: Invalid WMS Format')
            print('URL: ' + req_url)

        response_obj = get_url(req_url)
        
        # Check that we got HTTP 400 for invalid format parameter
        self.assertEqual(response_obj.code, 400, 'Expected HTTP 400 for invalid format parameter, got {}. URL: {}'.format(response_obj.code, req_url))
        
        response = response_obj.read()

        # Check if the response is valid XML
        try:
            XMLroot = ElementTree.XML(response)
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False
        self.assertTrue(xml_check, 'Response is not a valid XML file. URL: ' + req_url)

        # Check if the response matches the expected response
        decodedResponse = html.unescape(response.decode('utf-8'))
        with open(os.path.join(os.getcwd(), 'mapserver_test_data/InvalidGetMapFormatResponse.xml')) as f:
            expectedResponse = f.read()

        self.assertTrue(decodedResponse == expectedResponse,
                        'The response for performing a GetMap request with an invalid format does not match what\'s expected. Received reponse:\n{}'.format(decodedResponse))
        
    def test_request_invalid_getfeature_format(self):
        """
        47. Test a GetFeature request using an invalid format.
        """
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAME=Terra_Orbit_Dsc_Dots&OUTPUTFORMAT=gojson'
        if DEBUG:
            print('\nTesting: Invalid WMS Format')
            print('URL: ' + req_url)

        response_obj = get_url(req_url)
        
        # Check that we got HTTP 400 for invalid format parameter
        self.assertEqual(response_obj.code, 400, 'Expected HTTP 400 for invalid format parameter, got {}. URL: {}'.format(response_obj.code, req_url))
        
        response = response_obj.read()

        # Check if the response is valid XML
        try:
            XMLroot = ElementTree.XML(response)
            XMLdict = XmlDictConfig(XMLroot)
            xml_check = True
        except:
            xml_check = False
        self.assertTrue(xml_check, 'Response is not a valid XML file. URL: ' + req_url)

        # Check if the response matches the expected response
        decodedResponse = html.unescape(response.decode('utf-8'))
        with open(os.path.join(os.getcwd(), 'mapserver_test_data/InvalidGetFeatureFormatResponse.xml')) as f:
            expectedResponse = f.read()

        self.assertTrue(decodedResponse == expectedResponse,
                        'The response for performing a GetFeature request with an invalid format does not match what\'s expected. Received reponse:\n{}'.format(decodedResponse))

    def test_request_brunsli_jpeg(self):
        """
        48. Test requesting a brunsli layer JPEG
        """
        # For test data at src/test/mapserver_test_data/test_imagery
        # /test_brunsli_jpg/test_brunsli_jpg.{idx,mrf,pjg} :
        ref_hash = '78b65dff2f131313abf8b9abc3d1c04e'
        req_url = ('http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3'
                   '.0&REQUEST=GetMap&FORMAT=image%2Fjpeg&TRANSPARENT=true'
                   '&LAYERS=test_brunsli_jpg&CRS=EPSG%3A4326&STYLES=&WIDTH'
                   '=1024&HEIGHT=512&BBOX=-90,-180,90,180')  # -180,-90,180,90?
        if DEBUG:
            print('\nTesting: Request brunsli-compressed JPEG layer as a '
                  'JPEG via WMS')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Brunsli layer does not match what\'s '
                                      'expected. URL: ' + req_url)

    def test_wms_static_best_shapefile(self):
        """
        49. Tests that we can request a static "best" layer from standard shapefile.
        Make sure it reads from a static dummy shapefile without a year directory.
        """
        dest_dir = Path('/onearth/shapefiles/epsg4326/GRUMP_Settlements/')
        dest_dir.mkdir(parents=True, exist_ok=True)
        # Copy Vector Status for dummy data - we just need to check that MapServer reads from the expected location
        for file_path in Path('/home/oe2/onearth/src/test/mapserver_test_data/test_imagery/Vector_Status/2021/').iterdir():
            if file_path.is_file():
                copy(file_path, dest_dir / file_path.name.replace('Vector_Status-2021184000000', 'GRUMP_Settlements'))

        ref_hash = '8847f751293d470c3dd84937251d8233'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image/jpeg&TRANSPARENT=true&LAYERS=GRUMP_Settlements&CRS=EPSG:3857&STYLES=&WIDTH=256&HEIGHT=256&BBOX=-20037508.34,-20037508.34,20037508.34,20037508.34'
        if DEBUG:
            print('\nTesting: Request static best shapefile')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'static best shapefile layer request result does not match expected. URL: ' + req_url)
        rmtree(dest_dir)

    def test_wms_group_layer_with_shapefile(self):
        """
        50. Tests requesting a WMS group layer ("Settlements") that contains a vector layer
        (GRUMP_Settlements). The WMS time service must resolve the shapefile of each layer in the
        group, otherwise MapServer fails with "msShapefileOpen(): The requested shapefile cannot be found."
        """
        dest_dir = Path('/onearth/shapefiles/epsg4326/GRUMP_Settlements/')
        dest_dir.mkdir(parents=True, exist_ok=True)
        # Copy Vector Status for dummy data - we just need to check that MapServer reads from the expected location
        for file_path in Path('/home/oe2/onearth/src/test/mapserver_test_data/test_imagery/Vector_Status/2021/').iterdir():
            if file_path.is_file():
                copy(file_path, dest_dir / file_path.name.replace('Vector_Status-2021184000000', 'GRUMP_Settlements'))

        ref_hash = '8847f751293d470c3dd84937251d8233'
        req_url = 'http://localhost/wms/test/wms.cgi?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&FORMAT=image/jpeg&TRANSPARENT=true&LAYERS=Settlements&CRS=EPSG:3857&STYLES=&WIDTH=256&HEIGHT=256&BBOX=-20037508.34,-20037508.34,20037508.34,20037508.34'
        if DEBUG:
            print('\nTesting: Request group layer containing a shapefile')
            print('URL: ' + req_url)
        check_result = check_tile_request(req_url, ref_hash)
        self.assertTrue(check_result, 'Group layer containing a shapefile request result does not match expected. URL: ' + req_url)
        rmtree(dest_dir)

    # TEARDOWN

    @classmethod
    def tearDownClass(self):
        restart_apache()

if __name__ == '__main__':
    # Parse options before running tests
    parser = OptionParser()
    parser.add_option('-o', '--output', action='store', type='string', dest='outfile', default='test_mapserver_results.xml',
                      help='Specify XML output file (default is test_mapserver_results.xml')
    parser.add_option('-s', '--start_server', action='store_true', dest='start_server', help='Load test configuration into Apache and quit (for debugging)')
    parser.add_option('-d', '--debug', action='store_true', dest='debug', help='Output verbose debugging messages')
    (options, args) = parser.parse_args()

    # --start_server option runs the test Apache setup, then quits.
    if options.start_server:
        TestMapserver.setUpClass()
        sys.exit('Apache has been loaded with the test configuration. No tests run.')
    
    DEBUG = options.debug

    # Have to delete the arguments as they confuse unittest
    del sys.argv[1:]

    with open(options.outfile, 'wb') as f:
        print('\nStoring test results in "{0}"'.format(options.outfile))
        unittest.main(
            testRunner=xmlrunner.XMLTestRunner(output=f)
        )
