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

#
# Tests for time service
#

import os
import sys
import unittest
import xmlrunner
from optparse import OptionParser
import time
import valkey
import json
import requests
from oe_test_utils import seed_redis_data, seed_redis_best_data
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'modules', 'time_service'))
from time_service import OnearthTimeService

DEBUG = False



def redis_running():
    try:
        r = valkey.StrictValkey(host='localhost', port=6379, db=0)
        return r.ping()
    except valkey.exceptions.ConnectionError:
        return False


def remove_redis_layer(layer, db_keys=None):
    r = valkey.StrictValkey(host='localhost', port=6379, db=0)
    db_keystring = ''
    if db_keys:
        for key in db_keys:
            db_keystring += key + ':'
    r.delete('{0}layer:{1}:default'.format(db_keystring, layer[0]))
    r.delete('{0}layer:{1}:periods'.format(db_keystring, layer[0]))


class TestDateService(unittest.TestCase):
    @classmethod
    def setUpClass(self):
        # Start redis if not running
        if not redis_running():
            import subprocess
            subprocess.Popen(['redis-server'])
        time.sleep(2)
        if not redis_running():
            print("WARNING: Can't access Redis server. Tests may fail.")

        # Create time service instance
        time_service = OnearthTimeService()
        handler_func = time_service.time_service(
            {"handler_type": "redis", "host": "127.0.0.1"},
            {"filename_format": "basic"}
        )
        self.handler = staticmethod(handler_func)

    def test_get_all_records(self):
        # Tests that a blank inquiry to the date service returns all records.
        test_layers = [('test1_all_records', '2012-01-01',
                        '2012-01-01/2016-01-01/P1Y'),
                       ('test2_all_records', '2015-02-01T12:00:00',
                        '2012-01-01T00:00:00/2016-01-01T23:59:59/PT1S')]

        seed_redis_data(test_layers)

        response_body, headers, status_code = self.handler('', {}, {})
        res = json.loads(response_body)
        for layer in test_layers:
            layer_res = res.get(layer[0])
            self.assertIsNotNone(
                layer_res,
                'Layer {0} not found in list of all layers'.format(layer[0]))
            self.assertEqual(
                layer[1], layer_res['default'],
                'Layer {0} has incorrect "default" value -- got {1}, expected {2}'
                .format(layer[0], layer[1], layer_res['default']))
            if not DEBUG:
                remove_redis_layer(layer)

    def test_get_all_records_unsorted_set(self):
        # Tests that a blank inquiry to the date service returns all records when an unsorted set is used for :periods key
        test_layers = [('test1_all_records_unsorted_set', '2012-01-01',
                        '2012-01-01/2016-01-01/P1Y'),
                       ('test2_all_records_unsorted_set', '2015-02-01T12:00:00',
                        '2012-01-01T00:00:00/2016-01-01T23:59:59/PT1S')]

        seed_redis_data(test_layers, zset=False)

        response_body, headers, status_code = self.handler('', {}, {})
        res = json.loads(response_body)
        for layer in test_layers:
            layer_res = res.get(layer[0])
            self.assertIsNotNone(
                layer_res,
                'Layer {0} not found in list of all layers'.format(layer[0]))
            self.assertEqual(
                layer[1], layer_res['default'],
                'Layer {0} has incorrect "default" value -- got {1}, expected {2}'
                .format(layer[0], layer[1], layer_res['default']))
            if not DEBUG:
                remove_redis_layer(layer)

    def test_year_snap(self):
        test_layers = [('test1_year_snap', '2012-01-01',
                        '2012-01-01/2016-01-01/P1Y', '2013-06-06',
                        '2013-01-01T00:00:00Z'),
                       ('test2_year_snap', '2000-01-01',
                        '2000-01-01/2010-01-01/P5Y', '2006-05-05',
                        '2005-01-01T00:00:00Z')]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_day_snap(self):
        test_layers = [
            # Snap to beginning
            ('test1_day_snap', '2012-01-01', '2012-01-01/2016-01-01/P7D',
             '2012-01-02', '2012-01-01T00:00:00Z'),
            # Snap to interval
            ('test2_day_snap', '2012-01-01', '2012-01-01/2016-01-01/P7D',
             '2012-01-09', '2012-01-08T00:00:00Z'),
            # Snap across month
            ('test3_day_snap', '2012-01-01', '2012-01-01/2016-01-01/P7D',
             '2012-02-02', '2012-01-29T00:00:00Z'),
            # Snap to a leap day
            ('test4_day_snap', '2012-02-19', '2012-02-19/2016-01-01/P10D',
             '2012-03-01', '2012-02-29T00:00:00Z'),
            ('test5_day_snap', '2013-02-19', '2013-02-19/2016-01-01/P10D',
             '2013-03-01', '2013-03-01T00:00:00Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_month_snap(self):
        test_layers = [
            # Snap to beginning
            ('test1_month_snap', '2012-01-01', '2012-01-01/2016-01-01/P1M',
             '2012-01-06', '2012-01-01T00:00:00Z'),
            # Snap to interval
            ('test2_month_snap', '2012-01-01', '2012-01-01/2016-01-01/P2M',
             '2012-04-09', '2012-03-01T00:00:00Z'),
            # Snap across year
            ('test3_year_snap', '2012-01-01', '2012-12-01/2016-01-01/P2M',
             '2013-01-01', '2012-12-01T00:00:00Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_hour_snap(self):
        test_layers = [
            # Snap to beginning
            ('test1_hour_snap', '2012-01-01T00:00:00',
             '2012-01-01T00:00:00/2016-01-01T00:00:00/PT2H',
             '2012-01-01T01:30:00Z', '2012-01-01T00:00:00Z'),
            # Snap to interval
            ('test2_hour_snap', '2012-01-01T00:00:00',
             '2012-01-01T00:00:00/2016-01-01T00:00:00/PT2H',
             '2012-01-01T02:30:00Z', '2012-01-01T02:00:00Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_minute_snap(self):
        test_layers = [
            # Snap to beginning
            ('test1_minute_snap', '2012-01-01T00:00:00',
             '2012-01-01T00:00:00/2016-01-01T00:00:00/PT6M',
             '2012-01-01T00:05:00Z', '2012-01-01T00:00:00Z'),
            # Snap to interval
            ('test2_minute_snap', '2012-01-01T00:00:00',
             '2012-01-01T00:00:00/2016-01-01T00:00:00/PT6M',
             '2012-01-01T00:14:00Z', '2012-01-01T00:12:00Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_second_snap(self):
        test_layers = [
            # Snap to beginning
            ('test1_second_snap', '2012-01-01T00:00:00',
             '2012-01-01T00:00:00/2016-01-01T00:00:00/PT11S',
             '2012-01-01T00:00:10Z', '2012-01-01T00:00:00Z'),
            # Snap to interval
            ('test2_second_snap', '2012-01-01T00:00:00',
             '2012-01-01T00:00:00/2016-01-01T00:00:00/PT11S',
             '2012-01-01T00:00:12Z', '2012-01-01T00:00:11Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_bad_layer_error(self):
        response_body, headers, status_code = self.handler('layer=hack_blowfist&datetime=2000-10-01', {}, {})
        res = json.loads(response_body)
        err_msg = res['err_msg']
        expected_err = 'Invalid Layer'
        self.assertEqual(
            err_msg, expected_err,
            'Incorrect error message returned for nonexistent layer: was {0}, should be {1}'
            .format(err_msg, expected_err))

    def test_bad_date_error(self):
        test_layer = ('test1_bad_date', '2012-01-01T00:00:00',
                      '2012-01-01T00:00:00/2016-01-01T00:00:00/PT2H',
                      '2012-01-01T01:30:00', '2012-01-01T00:00:00Z')

        seed_redis_data([test_layer])

        query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
        response_body, headers, status_code = self.handler(query_string, {}, {})
        res = json.loads(response_body)
        err_msg = res['err_msg']
        expected_err = 'Invalid Date'
        self.assertEqual(
            err_msg, expected_err,
            'Incorrect error message bad date format: was {0}, should be {1}'.
            format(err_msg, expected_err))

        if not DEBUG:
            remove_redis_layer(test_layer)

    def test_out_of_range_error(self):
        test_layers = [
            # Before date range
            ('test1_out_of_range_err', '2012-01-01',
             '2012-01-01/2016-01-01/P1Y', '2010-01-01', None),
            # After date range
            ('test2_out_of_range_err', '2012-01-01',
             '2012-01-01/2016-01-01/P10D', '2016-01-11', None),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            err_msg = res['err_msg']
            expected_err = 'Date out of range'
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                err_msg, expected_err,
                'Incorrect error message bad date format: was {0}, should be {1}'
                .format(err_msg, expected_err))

    def test_single_db_keys(self):
        test_layers = [('test1_year_snap', '2012-01-01',
                        '2012-01-01/2016-01-01/P1Y', '2013-06-06',
                        '2013-01-01T00:00:00Z'),
                       ('test2_year_snap', '2000-01-01',
                        '2000-01-01/2010-01-01/P5Y', '2006-05-05',
                        '2005-01-01T00:00:00Z')]

        db_keys = ['test_db_key_1', 'test_db_key_2']

        for key in db_keys:
            seed_redis_data(test_layers, db_keys=[key])
            # Test data
            for test_layer in test_layers:
                query_string = 'layer={0}&datetime={1}&key1={2}'.format(test_layer[0], test_layer[3], key)
                response_body, headers, status_code = self.handler(query_string, {}, {})
                res = json.loads(response_body)
                returned_date = res['date']
                if not DEBUG:
                    remove_redis_layer(test_layer, db_keys=[key])
                self.assertEqual(
                    returned_date, test_layer[4],
                    'Error with date snapping: for with key {0}, date {1} was requested and date {2} was returned. Should be {3}'
                    .format(key, test_layer[3], returned_date, test_layer[4]))


    def test_best_layer(self):
        test_layers = [('test1_year_snap', '2012-01-01',
                        '2012-01-01/2016-01-01/P1Y', '2013-06-06',
                        '2013-01-01T00:00:00Z'),
                       ('test2_year_snap', '2000-01-01',
                        '2000-01-01/2010-01-01/P5Y', '2006-05-05',
                        '2005-01-01T00:00:00Z')]

        db_keys = ['test_db_key_1', 'test_db_key_2']

        best_filename = 'filename_v6_STD'
        
        for key in db_keys:
            seed_redis_data(test_layers, db_keys=[key])
            seed_redis_best_data(test_layers, best_filename, db_keys=[key])
            # Test data
            for test_layer in test_layers:
                query_string = 'layer={0}&datetime={1}&key1={2}'.format(test_layer[0], test_layer[3], key)
                response_body, headers, status_code = self.handler(query_string, {}, {})
                res = json.loads(response_body)
                print(f'res = {res}')
                returned_date = res['date']
                returned_prefix = res['prefix']
                if not DEBUG:
                    remove_redis_layer(test_layer, db_keys=[key])
                self.assertEqual(
                    returned_prefix, best_filename,
                    f'Error with date snapping: for with key {key}, date {test_layer[3]} was requested and date {returned_prefix} was returned. Should be {best_filename}')
                self.assertEqual(
                    returned_date, test_layer[4],
                    'Error with date snapping: for with key {0}, date {1} was requested and date {2} was returned. Should be {3}'
                    .format(key, test_layer[3], returned_date, test_layer[4]))
                self.assertRegex(res['filename'], best_filename)


    def test_multiple_db_keys(self):
        test_layers = [('test1_year_snap', '2012-01-01',
                        '2012-01-01/2016-01-01/P1Y', '2013-06-06',
                        '2013-01-01T00:00:00Z'),
                       ('test2_year_snap', '2000-01-01',
                        '2000-01-01/2010-01-01/P5Y', '2006-05-05',
                        '2005-01-01T00:00:00Z')]

        db_keys = [
            'test_db_key_1', 'test_db_key_2', 'test_db_key_3', 'test_db_key_4',
            'test_db_key_5'
        ]

        seed_redis_data(test_layers, db_keys=db_keys)
        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}&key1={2}&key2={3}&key3={4}&key4={5}&key5={6}'.format(test_layer[0], test_layer[3], db_keys[0], db_keys[1], db_keys[2], db_keys[3], db_keys[4])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer, db_keys=db_keys)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for with keys {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(db_keys, test_layer[3], returned_date, test_layer[4]))

    def test_multiple_periods(self):
        test_layers = [
            ('test1_multiple_snap', '2000-12-01', [
                '2000-07-03/2000-07-03/P1M', '2000-01-01/2000-06-01/P1M',
                '2000-08-01/2000-12-01/P1M'
            ], '2000-08-01', '2000-08-01T00:00:00Z'),
            ('test2_multiple_snap', '2012-01-01',
             ['2001-01-01/2001-12-27/P8D', '2002-01-01/2002-12-27/P8D'],
             '2002-01-01', '2002-01-01T00:00:00Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_multiple_periods_unsorted_set(self):
        test_layers = [
            ('test1_multiple_snap_unsorted_set', '2000-12-01', [
                '2000-07-03/2000-07-03/P1M', '2000-01-01/2000-06-01/P1M',
                '2000-08-01/2000-12-01/P1M'
            ], '2000-08-01', '2000-08-01T00:00:00Z'),
            ('test2_multiple_snap_unsorted_set', '2012-01-01',
             ['2001-01-01/2001-12-27/P8D', '2002-01-01/2002-12-27/P8D'],
             '2002-01-01', '2002-01-01T00:00:00Z'),
        ]

        seed_redis_data(test_layers, zset=False)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))
            
    def test_static_best(self):
        test_layers = [
            ('test1_static_best', '2899-12-31', [
                '1900-01-01/2899-12-31/P1000Y',
            ], '2000-08-01', '1900-01-01T00:00:00Z')
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            returned_filename = res['filename']
            filename = test_layer[0]        
            if not DEBUG:
                remove_redis_layer(test_layer)            
            self.assertEqual(
                returned_filename, filename,
                f'Error with static best: date {test_layer[3]} was requested and filename {returned_filename} was returned. Should be {filename}')
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with date snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_periods_begin_limit(self):
        # Test data
        limit = 100
        num_periods = 1000
        periods = []
        for i in range(0,num_periods):
            periods += ['{0}-01-01/{0}-01-01/P1Y'.format(str(i + 2000))]
        
        test_layers = [('test_begin_limit', '2012-01-01',
                        periods, '2013-06-06',
                        '2013-01-01T00:00:00Z')]
        seed_redis_data(test_layers)

        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}'.format(test_layer[0], limit)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                len(returned_periods), abs(limit),
                'Error with using the \'limit\' option: {0} periods were returned, when there should have been {1}'
                .format(len(returned_periods), abs(limit)))
            self.assertEqual(
                returned_periods, periods[:limit],
                'Error with using the \'limit\' option: the periods in the returned list were not the {0} first periods in ascending order.'.format(abs(limit)))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], num_periods,
                'Error: the returned value for \'periods_in_range\' was {0} when it should have been {1}.'.format(res[test_layer[0]]['periods_in_range'], num_periods)
            )

    def test_periods_end_limit(self):
        # Test data
        limit = -100
        num_periods = 1000
        periods = []
        for i in range(0,num_periods):
            periods += ['{0}-01-01/{0}-01-01/P1Y'.format(str(i + 2000))]
        
        test_layers = [('test_end_limit', '2012-01-01',
                        periods, '2013-06-06',
                        '2013-01-01T00:00:00Z')]
        seed_redis_data(test_layers)

        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}'.format(test_layer[0], limit)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                len(returned_periods), abs(limit),
                'Error with using the \'limit\' option: {0} periods were returned, when there should have been {1}'
                .format(len(returned_periods), abs(limit)))
            self.assertEqual(
                returned_periods, periods[limit:],
                'Error with using the \'limit\' option: the periods in the returned list were not the {0} most recent periods in ascending order.'.format(abs(limit)))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], num_periods,
                'Error: the returned value for \'periods_in_range\' was {0} when it should have been {1}.'.format(res[test_layer[0]]['periods_in_range'], num_periods)
            )

    def test_periods_larger_begin_limit(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D',
                    '2024-05-12/2024-05-29/P1D',
                    '2024-06-23/2024-06-29/P1D',
                    '2024-07-24/2024-08-12/P1D']
        limit = 50
        test_layers = [('test_larger_begin_limit', '2024-08-12',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}'.format(test_layer[0], limit)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, periods,
                'Error with requesting periods: got {0}, expected {1}.'.format(returned_periods, periods))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(periods),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(periods))
            )

    def test_periods_larger_end_limit(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D',
                    '2024-05-12/2024-05-29/P1D',
                    '2024-06-23/2024-06-29/P1D',
                    '2024-07-24/2024-08-12/P1D']
        limit = -50
        test_layers = [('test_larger_end_limit', '2024-08-12',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}'.format(test_layer[0], limit)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, periods,
                'Error with requesting periods: got {0}, expected {1}.'.format(returned_periods, periods))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(periods),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(periods))
            )

    def test_periods_skip(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D',
                    '2024-05-12/2024-05-29/P1D',
                    '2024-06-23/2024-06-29/P1D',
                    '2024-07-24/2024-08-12/P1D']
        skip = 4
        test_layers = [('test_periods_skip', '2024-08-12',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&skip={1}'.format(test_layer[0], skip)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, periods[skip:],
                'Error with requesting periods: got {0}, expected {1}.'.format(returned_periods, periods[skip + 1:]))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(periods),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(periods))
            )

    def test_periods_skip_all(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D',
                    '2024-05-12/2024-05-29/P1D',
                    '2024-06-23/2024-06-29/P1D',
                    '2024-07-24/2024-08-12/P1D']
        skip = 20
        test_layers = [('test_periods_skip_all', '2024-08-12',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&skip={1}'.format(test_layer[0], skip)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, [],
                'Error with requesting periods: got {0}, expected {1}.'.format(returned_periods, []))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(periods),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(periods))
            )

    def test_periods_begin_limit_skip(self):
        # Test data
        limit = 100
        skip = 50
        num_periods = 1000
        periods = []
        for i in range(0,num_periods):
            periods += ['{0}-01-01/{0}-01-01/P1Y'.format(str(i + 2000))]
        
        test_layers = [('test_begin_limit_skip', '2012-01-01',
                        periods, '2013-06-06',
                        '2013-01-01T00:00:00Z')]
        seed_redis_data(test_layers)

        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}&skip={2}'.format(test_layer[0], limit, skip)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                len(returned_periods), abs(limit),
                'Error with using the \'limit\' option with the \'skip\' option: {0} periods were returned, when there should have been {1}'
                .format(len(returned_periods), abs(limit)))
            self.assertEqual(
                returned_periods, periods[skip:skip + limit],
                'Error with using the \'limit\' option with the \'skip\' option: the periods in the returned list were not the periods between indices {0} and {1} in ascending order.'.format(skip, skip + limit, abs(limit)))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], num_periods,
                'Error: the returned value for \'periods_in_range\' was {0} when it should have been {1}.'.format(res[test_layer[0]]['periods_in_range'], num_periods)
            )

    def test_periods_begin_limit_skip_unsorted_set(self):
        # Test data
        limit = 100
        skip = 50
        num_periods = 1000
        periods = []
        for i in range(0,num_periods):
            periods += ['{0}-01-01/{0}-01-01/P1Y'.format(str(i + 2000))]
        
        test_layers = [('test_begin_limit_skip_unsorted_set', '2012-01-01',
                        periods, '2013-06-06',
                        '2013-01-01T00:00:00Z')]
        seed_redis_data(test_layers, zset=False)

        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}&skip={2}'.format(test_layer[0], limit, skip)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                len(returned_periods), abs(limit),
                'Error with using the \'limit\' option with the \'skip\' option: {0} periods were returned, when there should have been {1}'
                .format(len(returned_periods), abs(limit)))
            self.assertEqual(
                returned_periods, periods[skip:skip + limit],
                'Error with using the \'limit\' option with the \'skip\' option: the periods in the returned list were not the periods between indices {0} and {1} in ascending order.'.format(skip, skip + limit, abs(limit)))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], num_periods,
                'Error: the returned value for \'periods_in_range\' was {0} when it should have been {1}.'.format(res[test_layer[0]]['periods_in_range'], num_periods)
            )

    def test_periods_end_limit_skip(self):
        # Test data
        limit = -100
        skip = 50
        num_periods = 1000
        periods = []
        for i in range(0,num_periods):
            periods += ['{0}-01-01/{0}-01-01/P1Y'.format(str(i + 2000))]
        
        test_layers = [('test_end_limit', '2012-01-01',
                        periods, '2013-06-06',
                        '2013-01-01T00:00:00Z')]
        seed_redis_data(test_layers)

        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}&skip={2}'.format(test_layer[0], limit, skip)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                len(returned_periods), abs(limit),
                'Error with using the \'limit\' option: {0} periods were returned, when there should have been {1}'
                .format(len(returned_periods), abs(limit)))
            self.assertEqual(
                returned_periods, periods[limit - skip:-skip],
                'Error with using the \'limit\' option: the periods in the returned list were not the periods between indices {0} and {1} in ascending order.'.format(len(periods) + limit - skip, len(periods) - skip))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], num_periods,
                'Error: the returned value for \'periods_in_range\' was {0} when it should have been {1}.'.format(res[test_layer[0]]['periods_in_range'], num_periods)
            )

    def test_periods_larger_begin_limit_skip(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D',
                    '2024-05-12/2024-05-29/P1D',
                    '2024-06-23/2024-06-29/P1D',
                    '2024-07-24/2024-08-12/P1D']
        limit = 50
        skip = 4
        test_layers = [('test_larger_begin_limit_skip', '2024-08-12',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}&skip={2}'.format(test_layer[0], limit, skip)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, periods[skip:],
                'Error with requesting periods: got {0}, expected {1}.'.format(returned_periods, periods[skip + 1:]))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(periods),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(periods))
            )

    def test_periods_larger_end_limit_skip(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D',
                    '2024-05-12/2024-05-29/P1D',
                    '2024-06-23/2024-06-29/P1D',
                    '2024-07-24/2024-08-12/P1D']
        limit = -50
        skip = 4
        test_layers = [('test_larger_end_limit_skip', '2024-08-12',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&limit={1}&skip={2}'.format(test_layer[0], limit, skip)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, periods[:len(periods) - skip],
                'Error with requesting periods: got {0}, expected {1}.'.format(returned_periods, periods[:len(periods) - skip]))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(periods),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(periods))
            )
    
    def test_periods_range(self):
        # Test data
        periods = ['2024-01-01/2024-01-07/P1D',
                    '2024-01-11/2024-01-17/P1D']
        start_date = '2024-01-03'
        end_date = '2024-01-14'
        expected_periods = ['2024-01-03/2024-01-07/P1D',
                            '2024-01-11/2024-01-14/P1D']
        test_layers = [('test_range', '2014-01-17',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))

    def test_periods_range_on_bounds(self):
        # Test data
        periods = ['2023-01-01/2023-12-01/P1D',
                    '2024-01-01/2024-12-01/P1D',
                    '2025-01-01/2025-12-01/P1D',
                    '2026-01-01/2026-12-01/P1D',
                    '2027-01-01/2027-12-01/P1D',
                    '2028-01-01/2028-12-01/P1D',
                    '2029-01-01/2029-12-01/P1D',
                    '2030-01-01/2030-12-01/P1D',]
        start_date = '2024-01-01'
        end_date = '2028-01-01'
        expected_periods = ['2024-01-01/2024-12-01/P1D',
                            '2025-01-01/2025-12-01/P1D',
                            '2026-01-01/2026-12-01/P1D',
                            '2027-01-01/2027-12-01/P1D',
                            '2028-01-01/2028-01-01/P1D']
        test_layers = [('test_range_on_bounds', '2030-12-01',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))

    def test_periods_range_single_period(self):
        # Test data
        periods = ['2024-01-01/2024-01-17/P1D']
        start_date = '2024-01-03'
        end_date = '2024-01-14'
        expected_periods = ['2024-01-03/2024-01-14/P1D']
        test_layers = [('test_range_single_period', '2014-01-17',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))
    
    def test_periods_range_single_period_single_day(self):
        # Test data
        periods = ['2021-07-03/2021-07-03/P1D']
        start_date = '2021-07-01'
        end_date = '2021-07-14'
        expected_periods = ['2021-07-03/2021-07-03/P1D']
        test_layers = [('test_range_single_period_single_day', '2021-07-03',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))
        
    def test_periods_range_start_only(self):
        # Test data
        periods = ['2024-01-01/2024-01-07/P1D',
                    '2024-01-11/2024-01-17/P1D']
        start_date = '2024-01-03'
        expected_periods = ['2024-01-03/2024-01-07/P1D',
                            '2024-01-11/2024-01-17/P1D']
        test_layers = [('test_range_start_only', '2014-01-17',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}'.format(test_layer[0], start_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))

    def test_periods_range_end_only(self):
        # Test data
        periods = ['2024-01-01/2024-01-07/P1D',
                    '2024-01-11/2024-01-17/P1D']
        end_date = '2024-01-14'
        expected_periods = ['2024-01-01/2024-01-07/P1D',
                            '2024-01-11/2024-01-14/P1D']
        test_layers = [('test_range_end_only', '2014-01-17',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_end={1}'.format(test_layer[0], end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))

    def test_periods_out_of_range(self):
        # Test data
        periods = ['2024-01-01/2024-01-07/P1D',
                    '2024-01-11/2024-01-17/P1D']
        start_date = '2004-01-03'
        end_date = '2004-01-14'
        expected_periods = []
        expected_default = ''
        test_layers = [('test_out_of_range', '2014-01-17',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            returned_default = res[test_layers[0][0]]['default']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods out-of-range: got {0}, expected {1}.'.format(returned_periods, expected_periods))
            self.assertEqual(
                returned_default, expected_default,
                'Error with the returned default value for out-of-range periods: got {0}, expected {1}.'.format(returned_default, expected_default))

    def test_periods_range_snap(self):
        # Test data
        periods = ['2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D']
        start_date = '2024-01-02'
        end_date = '2024-01-14'
        expected_periods = ['2024-01-03/2024-01-07/P2D',
                            '2024-01-11/2024-01-13/P2D']
        test_layers = [('test_range', '2024-01-17',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))

    def test_periods_range_snap_time(self):
        # Test data
        periods = ['2024-01-01T00:00:00Z/2024-01-07T00:10:00Z/PT1M',
                    '2024-01-11T00:00:00Z/2024-01-17T21:22:20Z/PT10S']
        start_date = '2024-01-02T00:12:34Z'
        end_date = '2024-01-14T12:23:37Z'
        expected_periods = ['2024-01-02T00:13:00Z/2024-01-07T00:10:00Z/PT1M',
                            '2024-01-11T00:00:00Z/2024-01-14T12:23:30Z/PT10S']
        test_layers = [('test_range', '2024-01-17T21:22:20Z',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))

    def test_periods_range_snap_between_period_odd(self):
        # Test data
        periods = ['2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D']
        start_date = '2024-01-09'
        end_date = '2024-02-03'
        expected_periods = ['2024-01-11/2024-01-17/P2D']
        test_layers = [('test_range_between_period_odd', '2024-02-19',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(expected_periods),
                'Error: the returned value for \'periods_in_range\' was {0} when it should have been {1}.'.format(res[test_layer[0]]['periods_in_range'], len(expected_periods))
            )

    def test_periods_range_snap_between_period_even(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D']
        start_date = '2024-01-09'
        end_date = '2024-02-03'
        expected_periods = ['2024-01-11/2024-01-17/P2D']
        test_layers = [('test_range_between_period_even', '2024-02-19',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))

    def test_periods_no_data_between_range(self):
        # Test data
        periods = ['2023-01-01/2023-01-11/P10D']
        start_date = '2024-01-03'
        end_date = '2024-01-07'
        expected_periods = []
        test_layers = [('test_periods_no_data_between_range', '2024-01-11',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}'.format(test_layer[0], start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods where there is no data within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))

    def test_periods_no_data(self):
        expected_message = {'err_msg': 'Invalid Layer', 'status': 404}
        response_body, headers, status_code = self.handler('layer=nonexistent_layer', {}, {})
        res = json.loads(response_body)
        self.assertEqual(
            res, expected_message,
            'Error with requesting periods where there is no data: got {0}, expected {1}.'.format(res, expected_message))

    def test_periods_range_all_layers(self):
        # Test data
        layer_1_periods = ['2023-02-05/2023-02-09/P2D',
                            '2024-01-01/2024-01-07/P2D',
                            '2024-01-11/2024-01-17/P2D',
                            '2024-02-13/2024-02-19/P2D',
                            '2024-03-05/2024-04-07/P1D',
                            '2024-04-12/2024-05-25/P1D']
        layer_2_periods = ['2023-01-01/2024-04-01/P1M',
                            '2024-04-05/2024-04-09/P2D',
                            '2024-04-11/2024-04-17/P1D',
                            '2024-05-13/2024-05-19/P2D',
                            '2025-02-23/2025-07-12/P1D']
        layer_3_periods = ['2023-01-01/2023-04-01/P1M',
                            '2024-04-05/2024-04-09/P2D',
                            '2024-05-03/2024-05-09/P1D',
                            '2025-02-23/2025-07-12/P1D']                            
        start_date = '2024-02-14'
        end_date = '2024-05-16'
        layer_1_expected_periods = ['2024-02-15/2024-02-19/P2D',
                                    '2024-03-05/2024-04-07/P1D',
                                    '2024-04-12/2024-05-16/P1D']
        layer_1_expected_default = '2024-02-15'
        layer_2_expected_periods = ['2024-03-01/2024-04-01/P1M',
                                    '2024-04-05/2024-04-09/P2D',
                                    '2024-04-11/2024-04-17/P1D',
                                    '2024-05-13/2024-05-15/P2D']
        layer_2_expected_default = '2024-05-15'
        layer_3_expected_periods = ['2024-04-05/2024-04-09/P2D',
                                    '2024-05-03/2024-05-09/P1D']
        layer_3_expected_default = '2024-05-09'
        test_layers = [('test_range_layer_1', '2024-02-05',
                        layer_1_periods, layer_1_expected_default,
                        layer_1_expected_periods),
                        ('test_range_layer_2', '2025-07-12',
                        layer_2_periods, layer_2_expected_default,
                         layer_2_expected_periods),
                        ('test_range_layer_3', '2024-05-09',
                        layer_3_periods, layer_3_expected_default,
                        layer_3_expected_periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'periods_start={0}&periods_end={1}'.format(start_date, end_date)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layer[0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, test_layer[4],
                'Error with requesting periods within a range: for layer {0}, got {1}, expected {2}.'.format(test_layer[0], returned_periods, test_layer[4]))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(test_layer[4]),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(test_layer[4]))
            )
            self.assertEqual(
                res[test_layer[0]]['default'], test_layer[3],
                'Error: the returned value for \'default\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['default'], test_layer[3])
            )

    def test_periods_begin_limit_all_layers(self):
        # Test data
        layer_1_periods = ['2023-02-05/2023-02-09/P2D',
                            '2024-01-01/2024-01-07/P2D',
                            '2024-01-11/2024-01-17/P2D',
                            '2024-02-13/2024-02-19/P2D',
                            '2024-03-05/2024-04-07/P1D',
                            '2024-04-12/2024-05-25/P1D']
        layer_2_periods = ['2023-01-01/2024-04-01/P1M',
                            '2024-04-05/2024-04-09/P2D',
                            '2024-04-11/2024-04-17/P1D',
                            '2024-05-13/2024-05-19/P2D',
                            '2025-02-23/2025-07-12/P1D']
        layer_3_periods = ['2023-01-01/2023-04-01/P1M',
                            '2024-04-05/2024-04-09/P2D',
                            '2024-05-03/2024-05-09/P1D',
                            '2025-02-23/2025-07-12/P1D']                            
        limit = 2
        layer_1_expected_periods = ['2023-02-05/2023-02-09/P2D',
                                    '2024-01-01/2024-01-07/P2D']
        layer_1_expected_default = '2024-05-25'
        layer_2_expected_periods = ['2023-01-01/2024-04-01/P1M',
                                    '2024-04-05/2024-04-09/P2D']
        layer_2_expected_default = '2025-07-12'
        layer_3_expected_periods = ['2023-01-01/2023-04-01/P1M',
                                    '2024-04-05/2024-04-09/P2D']
        layer_3_expected_default = '2025-07-12'
        test_layers = [('test_begin_limit_layer_1', '2024-05-25',
                        layer_1_periods, layer_1_expected_default,
                        layer_1_expected_periods),
                        ('test_begin_limit_layer_2', '2025-07-12',
                        layer_2_periods, layer_2_expected_default,
                         layer_2_expected_periods),
                        ('test_begin_limit_layer_3', '2025-07-12',
                        layer_3_periods, layer_3_expected_default,
                        layer_3_expected_periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'limit={0}'.format(limit)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layer[0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            print("returned_periods:", returned_periods)
            print("test_layer[4]", test_layer[4])
            self.assertEqual(
                returned_periods, test_layer[4],
                'Error with requesting periods within a range: for layer {0}, got {1}, expected {2}.'.format(test_layer[0], returned_periods, test_layer[4]))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(test_layer[2]),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(test_layer[2]))
            )
            self.assertEqual(
                res[test_layer[0]]['default'], test_layer[3],
                'Error: the returned value for \'default\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['default'], test_layer[3])
            )

    def test_periods_end_limit_all_layers(self):
        # Test data
        layer_1_periods = ['2023-02-05/2023-02-09/P2D',
                            '2024-01-01/2024-01-07/P2D',
                            '2024-01-11/2024-01-17/P2D',
                            '2024-02-13/2024-02-19/P2D',
                            '2024-03-05/2024-04-07/P1D',
                            '2024-04-12/2024-05-25/P1D']
        layer_2_periods = ['2023-01-01/2024-04-01/P1M',
                            '2024-04-05/2024-04-09/P2D',
                            '2024-04-11/2024-04-17/P1D',
                            '2024-05-13/2024-05-19/P2D',
                            '2025-02-23/2025-07-12/P1D']
        layer_3_periods = ['2023-01-01/2023-04-01/P1M',
                            '2024-04-05/2024-04-09/P2D',
                            '2024-05-03/2024-05-09/P1D',
                            '2025-02-23/2025-07-12/P1D']                            
        limit = -2
        layer_1_expected_periods = ['2024-03-05/2024-04-07/P1D',
                                    '2024-04-12/2024-05-25/P1D']
        layer_1_expected_default = '2024-05-25'
        layer_2_expected_periods = ['2024-05-13/2024-05-19/P2D',
                                    '2025-02-23/2025-07-12/P1D']
        layer_2_expected_default = '2025-07-12'
        layer_3_expected_periods = ['2024-05-03/2024-05-09/P1D',
                                    '2025-02-23/2025-07-12/P1D']
        layer_3_expected_default = '2025-07-12'
        test_layers = [('test_end_limit_layer_1', '2024-05-25',
                        layer_1_periods, layer_1_expected_default,
                        layer_1_expected_periods),
                        ('test_end_limit_layer_2', '2025-07-12',
                        layer_2_periods, layer_2_expected_default,
                         layer_2_expected_periods),
                        ('test_end_limit_layer_3', '2025-07-12',
                        layer_3_periods, layer_3_expected_default,
                        layer_3_expected_periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'limit={0}'.format(limit)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layer[0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            print("returned_periods:", returned_periods)
            print("test_layer[4]", test_layer[4])
            self.assertEqual(
                returned_periods, test_layer[4],
                'Error with requesting periods within a range: for layer {0}, got {1}, expected {2}.'.format(test_layer[0], returned_periods, test_layer[4]))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], len(test_layer[2]),
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], len(test_layer[2]))
            )
            self.assertEqual(
                res[test_layer[0]]['default'], test_layer[3],
                'Error: the returned value for \'default\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['default'], test_layer[3])
            )

    def test_periods_range_begin_limit(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D',
                    '2024-05-12/2024-05-29/P1D',
                    '2024-06-23/2024-06-29/P1D']
        start_date = '2024-01-09'
        end_date = '2024-05-22'
        periods_in_range = 3
        expected_periods = ['2024-01-11/2024-01-17/P2D',
                            '2024-02-13/2024-02-19/P2D']
        limit = 2
        test_layers = [('test_range_begin_limit', '2024-06-29',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}&limit={3}'.format(test_layer[0], start_date, end_date, limit)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], periods_in_range,
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], periods_in_range)
            )

    def test_periods_range_end_limit(self):
        # Test data
        periods = ['2023-01-01/2023-01-07/P2D',
                    '2024-01-01/2024-01-07/P2D',
                    '2024-01-11/2024-01-17/P2D',
                    '2024-02-13/2024-02-19/P2D',
                    '2024-05-12/2024-05-29/P1D',
                    '2024-06-23/2024-06-29/P1D',
                    '2024-07-24/2024-08-12/P1D']
        start_date = '2024-01-09'
        end_date = '2024-06-25'
        periods_in_range = 4
        expected_periods = ['2024-05-12/2024-05-29/P1D',
                            '2024-06-23/2024-06-25/P1D']
        limit = -2
        test_layers = [('test_range_end_limit', '2024-08-12',
                        periods)]
        seed_redis_data(test_layers)
        for test_layer in test_layers:
            query_string = 'layer={0}&periods_start={1}&periods_end={2}&limit={3}'.format(test_layer[0], start_date, end_date, limit)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_periods = res[test_layers[0][0]]['periods']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_periods, expected_periods,
                'Error with requesting periods within a range: got {0}, expected {1}.'.format(returned_periods, expected_periods))
            self.assertEqual(
                res[test_layer[0]]['periods_in_range'], periods_in_range,
                'Error: the returned value for \'periods_in_range\' for layer {0} was {1} when it should have been {2}.'.format(test_layer[0], res[test_layer[0]]['periods_in_range'], periods_in_range)
            )

    def test_multi_unit_duration_snap(self):
        # Test multi-unit ISO8601 durations like P1DT2S, PT59M41S, etc.
        test_layers = [
            # Test P1DT2S (1 day + 2 seconds)
            ('test1_multi_unit_duration', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-01-10T00:00:00Z/P1DT2S',
             '2024-01-03T00:00:01Z', '2024-01-02T00:00:02Z'),
            # Test PT59M41S (59 minutes + 41 seconds)
            ('test2_multi_unit_duration', '2024-01-01T00:00:00Z',
             '2024-01-01T12:00:00Z/2024-01-01T12:00:00Z/PT59M41S',
             '2024-01-01T12:30:20Z', '2024-01-01T12:00:00Z'),
            # Test P1Y2M3DT4H5M6S (1 year + 2 months + 3 days + 4 hours + 5 minutes + 6 seconds)
            ('test3_multi_unit_duration', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2026-01-01T00:00:00Z/P1Y2M3DT4H5M6S',
             '2025-03-15T12:30:45Z', '2025-03-04T04:05:06Z'),
            # Test P1W2DT3H4M5S (1 week + 2 days + 3 hours + 4 minutes + 5 seconds)
            ('test4_multi_unit_duration', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-02-01T00:00:00Z/P1W2DT3H4M5S',
             '2024-01-15T06:30:20Z', '2024-01-10T03:04:05Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with multi-unit duration snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_multi_unit_duration_fixed_time_intervals(self):
        # Test that multi-unit durations without years/months are treated as fixed intervals
        test_layers = [
            # Test PT1H30M (1 hour + 30 minutes = 90 minutes = 5400 seconds)
            ('test1_fixed_multi_unit', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-01-02T00:00:00Z/PT1H30M',
             '2024-01-01T02:15:00Z', '2024-01-01T01:30:00Z'),
            # Test P1DT12H (1 day + 12 hours = 36 hours = 129600 seconds)
            ('test2_fixed_multi_unit', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-01-05T00:00:00Z/P1DT12H',
             '2024-01-02T18:00:00Z', '2024-01-02T12:00:00Z'),
            # Test PT45M30S (45 minutes + 30 seconds = 2730 seconds)
            ('test3_fixed_multi_unit', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-01-01T06:00:00Z/PT45M30S',
             '2024-01-01T01:30:15Z', '2024-01-01T00:45:30Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with fixed multi-unit duration snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_multi_unit_duration_non_fixed_intervals(self):
        # Test that multi-unit durations with years/months are treated as non-fixed intervals
        test_layers = [
            # Test P1Y1M (1 year + 1 month - non-fixed due to variable month lengths)
            ('test1_non_fixed_multi_unit', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2026-01-01T00:00:00Z/P1Y1M',
             '2025-03-15T00:00:00Z', '2025-02-01T00:00:00Z'),
            # Test P2M1D (2 months + 1 day - non-fixed due to months)
            ('test2_non_fixed_multi_unit', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-12-01T00:00:00Z/P2M1D',
             '2024-05-15T00:00:00Z', '2024-05-03T00:00:00Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with non-fixed multi-unit duration snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))

    def test_multi_unit_duration_edge_cases(self):
        # Test edge cases for multi-unit durations
        test_layers = [
            # Test P0DT1S (0 days + 1 second - just seconds)
            ('test1_edge_case', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-01-01T01:00:00Z/P0DT1S',
             '2024-01-01T00:00:30Z', '2024-01-01T00:00:30Z'),
            # Test PT0H0M1S (0 hours + 0 minutes + 1 second)
            ('test2_edge_case', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-01-01T00:01:00Z/PT0H0M1S',
             '2024-01-01T00:00:25Z', '2024-01-01T00:00:25Z'),
            # Test P1W (1 week only)
            ('test3_edge_case', '2024-01-01T00:00:00Z',
             '2024-01-01T00:00:00Z/2024-02-01T00:00:00Z/P1W',
             '2024-01-10T00:00:00Z', '2024-01-08T00:00:00Z'),
        ]

        seed_redis_data(test_layers)

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            returned_date = res['date']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                returned_date, test_layer[4],
                'Error with multi-unit duration edge case snapping: for period {0}, date {1} was requested and date {2} was returned. Should be {3}'
                .format(test_layer[2], test_layer[3], returned_date,
                        test_layer[4]))
            
    def test_day_snap_range(self):
        test_layers = [
            # Snap date is before range
            ('test1_day_snap_range', '2012-01-01', '2012-01-01/2016-01-01/P7D',
             '2012-01-02', 'Date out of range'),
            # Snap date is in range
            ('test2_day_snap_range', '2012-01-01', '2012-01-01/2016-01-01/P7D',
             '2014-01-09', '2014-01-05T00:00:00Z'),
            # Snap date is after range
            ('test3_day_snap_range', '2012-01-01', '2012-01-01/2016-01-01/P7D',
             '2017-02-02', 'Date out of range')
        ]
        seed_redis_data(test_layers)

        periods_start = '2014-01-01'
        periods_end = '2015-01-01'

        # Test data
        for test_layer in test_layers:
            query_string = 'layer={0}&datetime={1}&periods_start={2}&periods_end={3}'.format(test_layer[0], test_layer[3], periods_start, periods_end)
            response_body, headers, status_code = self.handler(query_string, {}, {})
            res = json.loads(response_body)
            try:
                result = res['date']
            except:
                result = res['err_msg']
            if not DEBUG:
                remove_redis_layer(test_layer)
            self.assertEqual(
                result, test_layer[4],
                'Error with date snapping with a time range for layer {0}: for period {1}, date {2} was requested and date {3} was returned. Should be {4}'
                .format(test_layer[0], test_layer[2], test_layer[3], result,
                        test_layer[4]))

    def test_time_service_invalid_date_returns_400(self):
        # Test that invalid date format returns HTTP 400
        test_layer = ['test_invalid_date_layer',
                      '2015-01-01/2015-01-05/P1D',
                      'dates',
                      'invalid-date',
                      'Invalid Date']

        seed_redis_data(test_layer)
        
        # Add config key to Redis so layer is recognized as valid
        r = valkey.StrictValkey(host='localhost', port=6379, db=0)
        r.sadd('layer:{0}:config'.format(test_layer[0]), 'P1D')

        query_string = 'layer={0}&datetime={1}'.format(test_layer[0], test_layer[3])
        response_body, headers, status_code = self.handler(query_string, {}, {})
        res = json.loads(response_body)

        if not DEBUG:
            # Clean up Redis config key
            r.delete('layer:{0}:config'.format(test_layer[0]))
            remove_redis_layer(test_layer)

        # Check that the response returns 400 Bad Request
        self.assertEqual(
            status_code, 400,
            'Expected HTTP 400 for invalid date format, got {}'.format(status_code))

        # Verify error message is present
        self.assertIn(
            'err_msg', res,
            'Expected error message in response for invalid date')

    def test_time_service_invalid_layer_returns_404(self):
        # Test that invalid layer returns HTTP 404
        query_string = 'layer=NonExistentLayer&datetime=2015-01-01'
        response_body, headers, status_code = self.handler(query_string, {}, {})
        res = json.loads(response_body)

        # Check that the response returns 404 Not found
        self.assertEqual(
            status_code, 404,
            'Expected HTTP 404 for invalid layer, got {}'.format(status_code))

        # Verify error message is present
        self.assertIn(
            'err_msg', res,
            'Expected error message in response for invalid layer')

    def test_time_service_invalid_limit_returns_400(self):
        # Test that non-integer limit parameter returns HTTP 400
        test_layer = ['test_invalid_limit_layer',
                      '2015-01-01/2015-01-05/P1D',
                      'dates',
                      '2015-01-03',
                      '2015-01-03']

        seed_redis_data(test_layer)

        query_string = 'layer={0}&limit=not_a_number'.format(test_layer[0])
        response_body, headers, status_code = self.handler(query_string, {}, {})
        res = json.loads(response_body)

        if not DEBUG:
            remove_redis_layer(test_layer)

        # Check that the response returns 400 Bad Request
        self.assertEqual(
            status_code, 400,
            'Expected HTTP 400 for invalid limit parameter, got {}'.format(status_code))

        # Verify error message is present
        self.assertIn(
            'err_msg', res,
            'Expected error message in response for invalid limit')

    def test_time_service_invalid_periods_start_returns_400(self):
        # Test that invalid periods_start parameter returns HTTP 400
        test_layer = ['test_invalid_periods_start_layer',
                      '2015-01-01/2015-01-05/P1D',
                      'dates',
                      '2015-01-03',
                      '2015-01-03']

        seed_redis_data(test_layer)

        query_string = 'layer={0}&periods_start=invalid-date-format'.format(test_layer[0])
        response_body, headers, status_code = self.handler(query_string, {}, {})
        res = json.loads(response_body)

        if not DEBUG:
            remove_redis_layer(test_layer)

        # Check that the response returns 400 Bad Request
        self.assertEqual(
            status_code, 400,
            'Expected HTTP 400 for invalid periods_start parameter, got {}'.format(status_code))

        # Verify error message is present
        self.assertIn(
            'err_msg', res,
            'Expected error message in response for invalid periods_start')

if __name__ == '__main__':
    # Parse options before running tests
    parser = OptionParser()
    parser.add_option(
        '-o',
        '--output',
        action='store',
        type='string',
        dest='outfile',
        default='test_time_service_results.xml',
        help='Specify XML output file (default is test_time_service_results.xml'
    )
    parser.add_option(
        '-d',
        '--debug',
        action='store_true',
        dest='debug',
        help='Output verbose debugging messages')
    (options, args) = parser.parse_args()

    DEBUG = options.debug

    # Have to delete the arguments as they confuse unittest
    del sys.argv[1:]

    with open(options.outfile, 'wb') as f:
        print('\nStoring test results in "{0}"'.format(options.outfile))
        unittest.main(testRunner=xmlrunner.XMLTestRunner(output=f))
