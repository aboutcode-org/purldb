#
# Copyright (c) nexB Inc. and others. All rights reserved.
# purldb is a trademark of nexB Inc.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/aboutcode-org/purldb for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

from datetime import datetime
from datetime import timezone as datetime_timezone

from django.test import SimpleTestCase

from packagedb.package_health import _parse_health_datetime


class ParseHealthDatetimeTestCase(SimpleTestCase):
    def test_empty_values_return_none(self):
        self.assertIsNone(_parse_health_datetime(None))
        self.assertIsNone(_parse_health_datetime(""))

    def test_invalid_string_returns_none(self):
        self.assertIsNone(_parse_health_datetime("not-a-date"))

    def test_naive_datetime_made_aware_utc(self):
        naive = datetime(2026, 10, 1, 12, 30, 0)
        expected = datetime(2026, 10, 1, 12, 30, 0, tzinfo=datetime_timezone.utc)
        self.assertEqual(_parse_health_datetime(naive), expected)

    def test_naive_iso_string_made_aware_utc(self):
        expected = datetime(2026, 10, 1, 12, 30, 0, tzinfo=datetime_timezone.utc)
        self.assertEqual(_parse_health_datetime("2026-10-01T12:30:00"), expected)

    def test_aware_datetime_and_iso_string_preserved(self):
        aware = datetime(2026, 10, 1, 12, 30, 0, tzinfo=datetime_timezone.utc)
        self.assertEqual(_parse_health_datetime(aware), aware)
        self.assertEqual(_parse_health_datetime("2026-10-01T12:30:00Z"), aware)
