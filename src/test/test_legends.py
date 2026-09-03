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
# Tests for oe_generate_legend.py
#

import os
import sys
import unittest
import xmlrunner
import filecmp
import re
import hashlib
import json
import platform
from optparse import OptionParser
from oe_test_utils import mrfgen_run_command as run_command

DEBUG = False

oe_generate_legend = "oe_generate_legend.py"

class TestOELegends(unittest.TestCase):
    
    def setUp(self):
        self.colormaps_json = "colormaps.json"
        self.testdata_path = os.path.join(os.getcwd(), 'legends_test_data/')
        test_config = open(self.testdata_path + self.colormaps_json, "r")
        self.colormaps = eval(test_config.read())
        self.colormap_files = []
        test_config.close()
        for key, value in self.colormaps.items():
            colormap = self.testdata_path + key + ".xml"
            self.colormap_files.append(colormap)
            if os.path.isfile(colormap) == False:
                run_command("curl -o " + colormap + " " + value['colormap'])
            
    def test_generate_legends(self):
        new_colormaps = self.colormaps.copy()

        for key, value in self.colormaps.items():
            colormap = self.testdata_path + key + ".xml"
            filename = os.path.splitext(colormap)[0]
            
            # Using lowercase _v for vertical outputs as reverted in the script
            png_v = oe_generate_legend + " -c " + colormap + " -f png -r vertical -o " + filename + "_v.png"
            png_h = oe_generate_legend + " -c " + colormap + " -f png -r horizontal -o " + filename + "_h.png"
            svg_v = oe_generate_legend + " -c " + colormap + " -f svg -r vertical -o " + filename + "_v.svg"
            svg_h = oe_generate_legend + " -c " + colormap + " -f svg -r horizontal -o " + filename + "_h.svg"

            run_command(png_v)
            run_command(png_h)
            run_command(svg_v)
            run_command(svg_h)

            png_v_hash = value["png_v"]
            png_h_hash = value["png_h"]
            svg_v_hash = value["svg_v"]
            svg_h_hash = value["svg_h"]

            # Independent hashes using context managers to prevent file locking/hashing bugs
            with open(filename + "_v.png", "rb") as png_v_file:
                new_colormaps[key]["png_v"] = hashlib.md5(png_v_file.read()).hexdigest()

            with open(filename + "_h.png", "rb") as png_h_file:
                new_colormaps[key]["png_h"] = hashlib.md5(png_h_file.read()).hexdigest()

            with open(filename + "_v.svg", "r") as svg_v_file:
                svg_v_file_str = re.sub('(id="[#A-Za-z0-9]{11,15}")', '', svg_v_file.read())
                svg_v_file_str = re.sub('(xlink:href="[#A-Za-z0-9]{12}")', '', svg_v_file_str)
                svg_v_file_str = re.sub(r'(clip-path="url\([#A-Za-z0-9]{12}\)")', '', svg_v_file_str)
                new_colormaps[key]["svg_v"] = hashlib.md5(svg_v_file_str.encode('utf-8')).hexdigest()

            with open(filename + "_h.svg", "r") as svg_h_file:
                svg_h_file_str = re.sub('(id="[#A-Za-z0-9]{11,15}")', '', svg_h_file.read())
                svg_h_file_str = re.sub('(xlink:href="[#A-Za-z0-9]{12}")', '', svg_h_file_str)
                svg_h_file_str = re.sub(r'(clip-path="url\([#A-Za-z0-9]{12}\)")', '', svg_h_file_str)
                new_colormaps[key]["svg_h"] = hashlib.md5(svg_h_file_str.encode('utf-8')).hexdigest()

            if png_v_hash != new_colormaps[key]["png_v"]:
                print('Vertical PNG legend for ' + key + ' does not match expected.')
            if png_h_hash != new_colormaps[key]["png_h"]:
                print('Horizontal PNG legend for ' + key + ' does not match expected.')
            if svg_v_hash != new_colormaps[key]["svg_v"]:
                print('Vertical SVG legend for ' + key + ' does not match expected.')
            if svg_h_hash != new_colormaps[key]["svg_h"]:
                print('Horizontal SVG legend for ' + key + ' does not match expected.')

        with open(self.testdata_path + 'new_colormaps.json', 'w') as new_config:
            json.dump(new_colormaps, new_config, sort_keys=True, indent=4)

        self.assertEqual(self.colormaps, new_colormaps, 'Inconsistent legends found')

    def tearDown(self):
        # Load the newly generated file to check if it matches the expected data
        with open(self.testdata_path + 'new_colormaps.json', 'r') as f:
            new_colormaps = json.load(f)

        if self.colormaps == new_colormaps:
            # If they match, clean up the temp file
            os.remove(self.testdata_path + 'new_colormaps.json')
        else:
            # If they don't match, print out the new hashes so they can be copied
            with open(self.testdata_path + 'new_colormaps.json', 'r') as f:
                print("\nResults:\n")
                print(f.read())
if __name__ == '__main__':
    # Parse options before running tests
    test_help_text = 'Tests for legend generation'
    parser = OptionParser()
    parser.add_option('-o', '--output', action='store', type='string', dest='outfile', default='test_legends_results.xml',
                      help='Specify XML output file (default is test_legends_results.xml')
    parser.add_option('-d', '--debug', action='store_true', dest='debug', help='Display verbose debugging messages')
    (options, args) = parser.parse_args()
    DEBUG = options.debug

    # Have to delete the arguments as they confuse unittest
    del sys.argv[1:]

    main_test_suite = unittest.TestSuite()
    test_loader = unittest.TestLoader()
    main_test_suite.addTests(test_loader.loadTestsFromTestCase(TestOELegends))

    with open(options.outfile, 'wb') as f:
        print('\nStoring test results in "{0}"'.format(options.outfile))
        test_runner = xmlrunner.XMLTestRunner(output=f)
        test_runner.run(main_test_suite)
