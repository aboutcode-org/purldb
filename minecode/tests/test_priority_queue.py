#
# Copyright (c) nexB Inc. and others. All rights reserved.
# purldb is a trademark of nexB Inc.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/aboutcode-org/purldb for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase as DjangoTestCase
from django.test import override_settings
from django.utils import timezone

from minecode import tasks
from minecode.models import PriorityResourceURI
from minecode.utils_test import JsonBasedTesting
from packagedb.models import Package


class PriorityQueueTests(JsonBasedTesting, DjangoTestCase):
    def test_process_request(self):
        package_count = Package.objects.all().count()
        self.assertEqual(0, package_count)

        purl_str = "pkg:maven/org.apache.twill/twill-core@0.12.0"
        download_url = "https://repo1.maven.org/maven2/org/apache/twill/twill-core/0.12.0/twill-core-0.12.0.jar"
        purl_sources_str = f"{purl_str}?classifier=sources"
        sources_download_url = "https://repo1.maven.org/maven2/org/apache/twill/twill-core/0.12.0/twill-core-0.12.0-sources.jar"

        p = PriorityResourceURI.objects.create(uri=purl_str)
        tasks.process_request(p)

        package_count = Package.objects.all().count()
        self.assertEqual(2, package_count)

        purls = [(package.purl, package.download_url) for package in Package.objects.all()]
        self.assertIn((purl_str, download_url), purls)
        self.assertIn((purl_sources_str, sources_download_url), purls)


class PriorityResourceURIEnqueueTests(DjangoTestCase):
    purl = "pkg:npm/lodash@4.17.21"

    @override_settings(PURLDB_ASYNC=True)
    @patch("django_rq.enqueue")
    def test_insert_enqueues_an_rq_job_after_commit(self, mock_enqueue):
        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            priority_resource_uri = PriorityResourceURI.objects.insert(self.purl)
        mock_enqueue.assert_not_called()

        for callback in callbacks:
            callback()
        mock_enqueue.assert_called_once_with(
            tasks.process_priority_resource_uri,
            priority_resource_uri_id=priority_resource_uri.pk,
        )

    @override_settings(PURLDB_ASYNC=False)
    @patch("django_rq.enqueue")
    @patch("minecode.tasks.process_priority_resource_uri")
    def test_insert_processes_in_process_when_not_async(self, mock_process, mock_enqueue):
        with self.captureOnCommitCallbacks(execute=True):
            priority_resource_uri = PriorityResourceURI.objects.insert(self.purl)
        mock_process.assert_called_once_with(priority_resource_uri.pk)
        mock_enqueue.assert_not_called()

    @override_settings(PURLDB_ASYNC=True)
    @patch("django_rq.enqueue")
    def test_insert_does_not_enqueue_a_duplicate_request(self, mock_enqueue):
        with self.captureOnCommitCallbacks(execute=True):
            PriorityResourceURI.objects.insert(self.purl)
            duplicate = PriorityResourceURI.objects.insert(self.purl)
        self.assertIsNone(duplicate)
        self.assertEqual(1, mock_enqueue.call_count)

    @override_settings(PURLDB_ASYNC=True)
    @patch("django_rq.enqueue")
    def test_priority_queue_command_enqueues_only_never_processed_requests(self, mock_enqueue):
        pending = PriorityResourceURI.objects.create(uri=self.purl, package_url=self.purl)
        PriorityResourceURI.objects.create(uri="pkg:npm/done@1.0.0", processed_date=timezone.now())
        PriorityResourceURI.objects.create(uri="pkg:npm/wip@1.0.0", wip_date=timezone.now())

        with self.captureOnCommitCallbacks(execute=True):
            call_command("priority_queue")

        mock_enqueue.assert_called_once_with(
            tasks.process_priority_resource_uri,
            priority_resource_uri_id=pending.pk,
        )


class ProcessPriorityResourceURITests(DjangoTestCase):
    purl = "pkg:npm/lodash@4.17.21"

    def setUp(self):
        self.priority_resource_uri = PriorityResourceURI.objects.create(
            uri=self.purl,
            package_url=self.purl,
            source_uri="pkg:npm/lodash-src@4.17.21",
            addon_pipelines=["inspect_elf_binaries"],
            priority=50,
        )

    @patch("minecode.tasks.priority_router.process")
    def test_process_priority_resource_uri_calls_the_collector(self, mock_process):
        mock_process.return_value = None
        tasks.process_priority_resource_uri(self.priority_resource_uri.pk)

        mock_process.assert_called_once_with(
            self.purl,
            source_purl="pkg:npm/lodash-src@4.17.21",
            addon_pipelines=["inspect_elf_binaries"],
            priority=50,
        )
        self.priority_resource_uri.refresh_from_db()
        self.assertIsNotNone(self.priority_resource_uri.processed_date)
        self.assertIsNone(self.priority_resource_uri.wip_date)
        self.assertIsNone(self.priority_resource_uri.processing_error)

    @patch("minecode.tasks.priority_router.process")
    def test_process_priority_resource_uri_stores_returned_errors(self, mock_process):
        mock_process.return_value = "Unable to fetch lodash"
        tasks.process_priority_resource_uri(self.priority_resource_uri.pk)

        self.priority_resource_uri.refresh_from_db()
        self.assertEqual("Unable to fetch lodash", self.priority_resource_uri.processing_error)
        self.assertIsNotNone(self.priority_resource_uri.processed_date)
        self.assertIsNone(self.priority_resource_uri.wip_date)

    @patch("minecode.tasks.priority_router.process")
    def test_process_priority_resource_uri_stores_exceptions(self, mock_process):
        mock_process.side_effect = ValueError("boom")
        tasks.process_priority_resource_uri(self.priority_resource_uri.pk)

        self.priority_resource_uri.refresh_from_db()
        self.assertIn(
            "Error: Failed to process PriorityResourceURI",
            self.priority_resource_uri.processing_error,
        )
        self.assertIn("ValueError", self.priority_resource_uri.processing_error)
        self.assertIsNotNone(self.priority_resource_uri.processed_date)
        self.assertIsNone(self.priority_resource_uri.wip_date)

    def test_process_priority_resource_uri_reports_unsupported_purls(self):
        priority_resource_uri = PriorityResourceURI.objects.create(uri="pkg:bitbucket/a/b@1.0")
        tasks.process_priority_resource_uri(priority_resource_uri.pk)

        priority_resource_uri.refresh_from_db()
        self.assertEqual(
            "No route available for pkg:bitbucket/a/b@1.0",
            priority_resource_uri.processing_error,
        )
        self.assertIsNotNone(priority_resource_uri.processed_date)

    @patch("minecode.tasks.priority_router.process")
    def test_process_priority_resource_uri_skips_processed_requests(self, mock_process):
        processed_date = timezone.now()
        self.priority_resource_uri.processed_date = processed_date
        self.priority_resource_uri.save()

        tasks.process_priority_resource_uri(self.priority_resource_uri.pk)

        mock_process.assert_not_called()
        self.priority_resource_uri.refresh_from_db()
        self.assertEqual(processed_date, self.priority_resource_uri.processed_date)

    @patch("minecode.tasks.priority_router.process")
    def test_process_priority_resource_uri_skips_requests_in_progress(self, mock_process):
        self.priority_resource_uri.wip_date = timezone.now()
        self.priority_resource_uri.save()

        tasks.process_priority_resource_uri(self.priority_resource_uri.pk)

        mock_process.assert_not_called()
        self.priority_resource_uri.refresh_from_db()
        self.assertIsNone(self.priority_resource_uri.processed_date)

    @patch("minecode.tasks.priority_router.process")
    def test_process_priority_resource_uri_ignores_deleted_requests(self, mock_process):
        pk = self.priority_resource_uri.pk
        self.priority_resource_uri.delete()

        tasks.process_priority_resource_uri(pk)

        mock_process.assert_not_called()
