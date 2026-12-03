#
# Copyright (c) nexB Inc. and others. All rights reserved.
# purldb is a trademark of nexB Inc.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/aboutcode-org/purldb for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

import json
import os
from datetime import timedelta
from unittest import mock
from uuid import uuid4

from django.test import TestCase
from django.test import TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APIClient
from packageurl import PackageURL
from univers.versions import MavenVersion

from minecode.models import PriorityResourceURI
from minecode.models import ScannableURI
from minecode.tests import FIXTURES_REGEN
from minecode.utils_test import JsonBasedTesting
from packagedb.models import Package
from packagedb.models import DependentPackage
from packagedb.models import PackageActivity
from packagedb.models import PackageContentType
from packagedb.models import PackageHealthMetrics
from packagedb.models import PackageSet
from packagedb.models import PackageWatch
from packagedb.models import Resource


class ResourceAPITestCase(JsonBasedTesting, TestCase):
    test_data_dir = os.path.join(os.path.dirname(__file__), "testfiles")

    def setUp(self):
        self.package1 = Package.objects.create(
            download_url="https://test-url.com/package1.tar.gz",
            type="type1",
            name="name1",
        )

        self.package2 = Package.objects.create(
            download_url="https://test-url.com/package2.tar.gz",
            type="type2",
            name="name2",
        )

        self.resource1 = Resource.objects.create(
            package=self.package1,
            path="package1/contents1.txt",
            size=101,
            sha1="testsha11",
            md5="testmd51",
            sha256="testsha2561",
            sha512="testsha5121",
            git_sha1="testgit_sha11",
            is_file=True,
            extra_data=json.dumps({"test1": "data1"}),
        )

        self.resource2 = Resource.objects.create(
            package=self.package2,
            path="package2/contents2.txt",
            size=102,
            sha1="testsha12",
            md5="testmd52",
            sha256="testsha2562",
            sha512="testsha5122",
            git_sha1="testgit_sha12",
            is_file=True,
            extra_data=json.dumps({"test2": "data2"}),
        )

        self.test_url = "http://testserver/api/packages/{}/"

        self.client = APIClient()

    def test_api_resource_list_endpoint(self):
        response = self.client.get("/api/resources/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(2, response.data.get("count"))

    def test_api_resource_retrieve_endpoint(self):
        response = self.client.get(f"/api/resources/{self.resource1.sha1}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data.get("package"), self.test_url.format(str(self.package1.uuid))
        )
        self.assertEqual(response.data.get("purl"), self.package1.package_url)
        self.assertEqual(response.data.get("path"), self.resource1.path)
        self.assertEqual(response.data.get("size"), self.resource1.size)
        self.assertEqual(response.data.get("sha1"), self.resource1.sha1)
        self.assertEqual(response.data.get("md5"), self.resource1.md5)
        self.assertEqual(response.data.get("sha256"), self.resource1.sha256)
        self.assertEqual(response.data.get("sha512"), self.resource1.sha512)
        self.assertEqual(response.data.get("git_sha1"), self.resource1.git_sha1)
        self.assertEqual(response.data.get("extra_data"), self.resource1.extra_data)
        self.assertEqual(response.data.get("type"), self.resource1.type)

    def test_api_resource_list_endpoint_returns_none_when_filtering_by_non_uuid_value(
        self,
    ):
        response = self.client.get("/api/resources/?package={}".format("not-a-uuid"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(0, response.data.get("count"))

    def test_api_resource_list_endpoint_returns_none_when_filtering_by_wrong_uuid(self):
        response = self.client.get(
            "/api/resources/?package={}".format("4eb22e66-3e1c-4818-9b5e-858008a7c2b5")
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(0, response.data.get("count"))

    def test_api_resource_list_endpoint_returns_none_when_filtering_by_blank_uuid(self):
        response = self.client.get("/api/resources/?package={}".format(""))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(2, response.data.get("count"))

    def test_api_resource_list_endpoint_filters_by_package1_uuid(self):
        response = self.client.get(f"/api/resources/?package={self.package1.uuid}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data.get("count"))

        test_resource = response.data.get("results")[0]
        self.assertEqual(
            test_resource.get("package"), self.test_url.format(str(self.package1.uuid))
        )
        self.assertEqual(test_resource.get("purl"), self.package1.package_url)
        self.assertEqual(test_resource.get("path"), self.resource1.path)
        self.assertEqual(test_resource.get("size"), self.resource1.size)
        self.assertEqual(test_resource.get("sha1"), self.resource1.sha1)
        self.assertEqual(test_resource.get("md5"), self.resource1.md5)
        self.assertEqual(test_resource.get("sha256"), self.resource1.sha256)
        self.assertEqual(test_resource.get("sha512"), self.resource1.sha512)
        self.assertEqual(test_resource.get("git_sha1"), self.resource1.git_sha1)
        self.assertEqual(test_resource.get("extra_data"), self.resource1.extra_data)
        self.assertEqual(test_resource.get("type"), self.resource1.type)

    def test_api_resource_list_endpoint_filters_by_package2_uuid(self):
        response = self.client.get(f"/api/resources/?package={self.package2.uuid}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data.get("count"))

        test_resource = response.data.get("results")[0]
        self.assertEqual(
            test_resource.get("package"), self.test_url.format(str(self.package2.uuid))
        )
        self.assertEqual(test_resource.get("purl"), self.package2.package_url)
        self.assertEqual(test_resource.get("path"), self.resource2.path)
        self.assertEqual(test_resource.get("size"), self.resource2.size)
        self.assertEqual(test_resource.get("sha1"), self.resource2.sha1)
        self.assertEqual(test_resource.get("md5"), self.resource2.md5)
        self.assertEqual(test_resource.get("sha256"), self.resource2.sha256)
        self.assertEqual(test_resource.get("sha512"), self.resource2.sha512)
        self.assertEqual(test_resource.get("git_sha1"), self.resource2.git_sha1)
        self.assertEqual(test_resource.get("extra_data"), self.resource2.extra_data)
        self.assertEqual(test_resource.get("type"), self.resource2.type)

    def test_api_resource_list_endpoint_returns_none_when_filtering_by_wrong_purl(self):
        response = self.client.get("/api/resources/?purl={}".format("pkg:npm/test@1.0.0"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(0, response.data.get("count"))

    def test_api_resource_list_endpoint_filters_by_package1_purl(self):
        response = self.client.get(f"/api/resources/?purl={self.package1.package_url}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data.get("count"))

        test_resource = response.data.get("results")[0]
        self.assertEqual(
            test_resource.get("package"), self.test_url.format(str(self.package1.uuid))
        )
        self.assertEqual(test_resource.get("purl"), self.package1.package_url)
        self.assertEqual(test_resource.get("path"), self.resource1.path)
        self.assertEqual(test_resource.get("size"), self.resource1.size)
        self.assertEqual(test_resource.get("sha1"), self.resource1.sha1)
        self.assertEqual(test_resource.get("md5"), self.resource1.md5)
        self.assertEqual(test_resource.get("sha256"), self.resource1.sha256)
        self.assertEqual(test_resource.get("sha512"), self.resource1.sha512)
        self.assertEqual(test_resource.get("git_sha1"), self.resource1.git_sha1)
        self.assertEqual(test_resource.get("extra_data"), self.resource1.extra_data)
        self.assertEqual(test_resource.get("type"), self.resource1.type)

    def test_api_resource_list_endpoint_filters_by_package2_purl(self):
        response = self.client.get(f"/api/resources/?purl={self.package2.package_url}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data.get("count"))

        test_resource = response.data.get("results")[0]
        self.assertEqual(
            test_resource.get("package"), self.test_url.format(str(self.package2.uuid))
        )
        self.assertEqual(test_resource.get("purl"), self.package2.package_url)
        self.assertEqual(test_resource.get("path"), self.resource2.path)
        self.assertEqual(test_resource.get("size"), self.resource2.size)
        self.assertEqual(test_resource.get("sha1"), self.resource2.sha1)
        self.assertEqual(test_resource.get("md5"), self.resource2.md5)
        self.assertEqual(test_resource.get("sha256"), self.resource2.sha256)
        self.assertEqual(test_resource.get("sha512"), self.resource2.sha512)
        self.assertEqual(test_resource.get("git_sha1"), self.resource2.git_sha1)
        self.assertEqual(test_resource.get("extra_data"), self.resource2.extra_data)
        self.assertEqual(test_resource.get("type"), self.resource2.type)

    def test_api_resource_filter_by_checksums(self):
        sha1s = [
            "testsha11",
            "testsha12",
        ]
        data = {"sha1": sha1s}
        response = self.client.post("/api/resources/filter_by_checksums/", data=data)
        self.assertEqual(2, response.data["count"])
        expected = self.get_test_loc("api/resource-filter_by_checksums-expected.json")
        self.check_expected_results(
            response.data["results"],
            expected,
            fields_to_remove=["url", "uuid", "package"],
            regen=FIXTURES_REGEN,
        )

        data = {"does-not-exist": "dne"}
        response = self.client.post("/api/resources/filter_by_checksums/", data=data)
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response.status_code)
        expected_status = "Unsupported field(s) given: does-not-exist"
        self.assertEqual(expected_status, response.data["status"])

        data = {}
        response = self.client.post("/api/resources/filter_by_checksums/", data=data)
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response.status_code)
        expected_status = "No values provided"
        self.assertEqual(expected_status, response.data["status"])


class PackageApiTestCase(JsonBasedTesting, TestCase):
    test_data_dir = os.path.join(os.path.dirname(__file__), "testfiles")

    def setUp(self):
        self.package_data = {
            "type": "generic",
            "namespace": "generic",
            "name": "Foo",
            "version": "12.34",
            "qualifiers": "test_qual=qual",
            "subpath": "test_subpath",
            "download_url": "http://example.com",
            "filename": "Foo.zip",
            "sha1": "testsha1",
            "md5": "testmd5",
            "size": 101,
        }

        self.package = Package.objects.create(**self.package_data)
        self.package.refresh_from_db()

        self.package.append_to_history("test-message")
        self.package.save()

        self.package_data2 = {
            "type": "npm",
            "namespace": "example",
            "name": "Bar",
            "version": "56.78",
            "qualifiers": "",
            "subpath": "",
            "download_url": "http://somethingelse.org",
            "filename": "Bar.zip",
            "sha1": "testsha1-2",
            "md5": "testmd5-2",
            "size": 100,
        }
        self.package2 = Package.objects.create(**self.package_data2)
        self.package2.refresh_from_db()

        self.package_data3 = {
            "type": "jar",
            "namespace": "sample",
            "name": "Baz",
            "version": "90.12",
            "qualifiers": "",
            "subpath": "",
            "download_url": "http://anotherexample.com",
            "filename": "Baz.zip",
            "sha1": "testsha1-3",
            "md5": "testmd5-3",
            "size": 100,
        }
        self.package3 = Package.objects.create(**self.package_data3)
        self.package3.refresh_from_db()

        self.package_data4 = {
            "type": "jar",
            "namespace": "sample",
            "name": "Baz",
            "version": "90.123",
            "qualifiers": "",
            "subpath": "",
            "download_url": "http://anothersample.com",
            "filename": "Baz.zip",
            "sha1": "testsha1-4",
            "md5": "testmd5-3",
            "size": 100,
            "package_content": PackageContentType.BINARY,
        }
        self.package4 = Package.objects.create(**self.package_data4)
        self.package4.refresh_from_db()

        self.package_data5 = {
            "type": "maven",
            "namespace": "foot",
            "name": "baz",
            "version": "90.123",
            "qualifiers": "classifier=source",
            "subpath": "",
            "download_url": "http://test-maven.com",
            "filename": "Baz.zip",
            "sha1": "testsha1-5",
            "md5": "testmd5-11",
            "size": 100,
            "package_content": PackageContentType.SOURCE_ARCHIVE,
            "declared_license_expression": "MIT",
        }

        self.package5 = Package.objects.create(**self.package_data5)
        self.package5.refresh_from_db()

        self.package_data6 = {
            "type": "maven",
            "namespace": "fooo",
            "name": "baz",
            "version": "90.123",
            "qualifiers": "",
            "subpath": "",
            "download_url": "http://test-maven-11.com",
            "filename": "Baz.zip",
            "sha1": "testsha1-6",
            "md5": "testmd5-11",
            "size": 100,
            "package_content": PackageContentType.BINARY,
        }

        self.package6 = Package.objects.create(**self.package_data6)
        self.package6.refresh_from_db()

        self.package_data7 = {
            "type": "github",
            "namespace": "glue",
            "name": "cat",
            "version": "90.123",
            "qualifiers": "",
            "subpath": "",
            "download_url": "http://test-maven-111.com",
            "filename": "Baz.zip",
            "sha1": "testsha1-7",
            "md5": "testmd5-11",
            "size": 100,
            "copyright": "BACC",
            "package_content": PackageContentType.SOURCE_REPO,
        }

        self.package7 = Package.objects.create(**self.package_data7)
        self.package7.refresh_from_db()

        self.packageset_1 = PackageSet.objects.create()
        self.packageset_1.packages.add(self.package6)
        self.packageset_1.packages.add(self.package5)
        self.packageset_1.packages.add(self.package7)

        self.test_url = "http://testserver/api/packages/{}/"

        self.client = APIClient()

        self.package_dependency = DependentPackage.objects.create(
            package=self.package,
            purl="pkg:generic/dep1",
        )
        self.package_dependency2 = DependentPackage.objects.create(
            package=self.package,
            purl="pkg:generic/dep2",
        )

    def test_package_api_list_endpoint(self):
        response = self.client.get("/api/packages/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(7, response.data.get("count"))

    def test_package_api_list_endpoint_filter(self):
        for key, value in self.package_data.items():
            response = self.client.get(f"/api/packages/?{key}={value}")
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(1, response.data.get("count"))

    def test_package_api_list_endpoint_filter_by_purl_fields_ignores_case(self):
        for key, value in self.package_data.items():
            # Skip non-purl fields
            if key not in ["type", "namespace", "name"]:
                continue

            response = self.client.get(f"/api/packages/?{key}={value.lower()}")
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(1, response.data.get("count"))

            response = self.client.get(f"/api/packages/?{key}={value.upper()}")
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(1, response.data.get("count"))

    def test_package_api_list_endpoint_search(self):
        # Create a dummy package to verify search filter works.
        Package.objects.create(
            type="generic",
            namespace="dummy-namespace",
            name="dummy-name",
            version="12.35",
            download_url="https://dummy.com/dummy",
        )

        response = self.client.get("/api/packages/?search={}".format("generic"))
        assert response.data.get("count") == 2
        response = self.client.get("/api/packages/?search={}".format("dummy"))
        assert response.data.get("count") == 1
        response = self.client.get("/api/packages/?search={}".format("DUMMY"))
        assert response.data.get("count") == 1
        response = self.client.get("/api/packages/?search={}".format("12.35"))
        assert response.data.get("count") == 1
        response = self.client.get("/api/packages/?search={}".format("https://dummy.com/dummy"))
        assert response.data.get("count") == 1

    def test_package_api_retrieve_endpoint(self):
        response = self.client.get(f"/api/packages/{self.package.uuid}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        for key, value in response.data.items():
            # Handle the API-only `url` key
            if key == "url":
                self.assertEqual(value, self.test_url.format(str(self.package.uuid)))
                continue

            if key in ["type", "namespace", "name", "version", "qualifiers", "subpath"]:
                self.assertEqual(value, getattr(self.package, key))
                continue

            if key == "history":
                url = reverse("api:package-history", args=[self.package.uuid])
                self.assertIn(url, value)

            self.assertTrue(hasattr(self.package, key))
            if key in self.package_data.keys():
                self.assertEqual(value, getattr(self.package, key))

    def test_api_package_latest_version_action(self):
        p1 = Package.objects.create(
            download_url="http://a.a", type="generic", name="name", version="1.0"
        )
        p2 = Package.objects.create(
            download_url="http://b.b", type="generic", name="name", version="2.0"
        )
        p3 = Package.objects.create(
            download_url="http://c.c", type="generic", name="name", version="3.0"
        )

        response = self.client.get(reverse("api:package-latest-version", args=[p1.uuid]))
        self.assertEqual("3.0", response.data["version"])

        response = self.client.get(reverse("api:package-latest-version", args=[p2.uuid]))
        self.assertEqual("3.0", response.data["version"])

        response = self.client.get(reverse("api:package-latest-version", args=[p3.uuid]))
        self.assertEqual("3.0", response.data["version"])

    def test_api_package_resources_action(self):
        # create 10 resources
        for i in range(0, 10):
            Resource.objects.create(package=self.package, path=f"path{i}/")

        response = self.client.get(reverse("api:package-resources", args=[self.package.uuid]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(10, response.data["count"])

        for result, i in zip(response.data["results"], range(0, 10)):
            self.assertEqual(result.get("path"), f"path{i}/")

    def test_api_package_list_endpoint_multiple_char_filters(self):
        filters = f"?md5={self.package.md5}&md5={self.package2.md5}"
        response = self.client.get(f"/api/packages/{filters}")
        self.assertEqual(2, response.data["count"])
        purls = [result.get("purl") for result in response.data["results"]]
        self.assertIn(self.package.purl, purls)
        self.assertIn(self.package2.purl, purls)
        self.assertNotIn(self.package3.purl, purls)

        filters = f"?sha1={self.package2.sha1}&sha1={self.package3.sha1}"
        response = self.client.get(f"/api/packages/{filters}")
        self.assertEqual(2, response.data["count"])
        purls = [result.get("purl") for result in response.data["results"]]
        self.assertIn(self.package2.purl, purls)
        self.assertIn(self.package3.purl, purls)
        self.assertNotIn(self.package.purl, purls)

    def test_package_api_filter_by_checksums(self):
        sha1s = [
            "testsha1",
            "testsha1-2",
            "testsha1-3",
            "testsha1-4",
            "testsha1-6",
        ]
        data = {
            "sha1": sha1s,
        }
        response = self.client.post("/api/packages/filter_by_checksums/", data=data)
        self.assertEqual(5, response.data["count"])
        results = sorted(response.data["results"], key=lambda x: x["filename"])
        expected = self.get_test_loc("api/package-filter_by_checksums-expected.json")
        self.check_expected_results(
            results,
            expected,
            fields_to_remove=["url", "uuid", "resources", "package_sets", "history"],
            regen=FIXTURES_REGEN,
        )
        data["enhance_package_data"] = True
        enhanced_response = self.client.post("/api/packages/filter_by_checksums/", data=data)
        self.assertEqual(5, len(enhanced_response.data["results"]))
        expected = self.get_test_loc(
            "api/package-filter_by_checksums-enhanced-package-data-expected.json"
        )
        self.check_expected_results(
            enhanced_response.data["results"],
            expected,
            fields_to_remove=["url", "uuid", "resources", "package_sets", "history"],
            regen=FIXTURES_REGEN,
        )

        data = {"does-not-exist": "dne"}
        response = self.client.post("/api/packages/filter_by_checksums/", data=data)
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response.status_code)
        expected_status = "Unsupported field(s) given: does-not-exist"
        self.assertEqual(expected_status, response.data["status"])

        data = {}
        response = self.client.post("/api/packages/filter_by_checksums/", data=data)
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response.status_code)
        expected_status = "No values provided"
        self.assertEqual(expected_status, response.data["status"])

    def test_package_api_sbom_endpoint(self):
        response = self.client.get(f"/api/packages/{self.package.uuid}/sbom/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected = self.get_test_loc("sbom/package-sbom-expected.json")
        self.check_expected_results(
            response.data,
            expected,
            fields_to_remove=["serialNumber", "bom-ref", "timestamp", "ref", "properties"],
            regen=FIXTURES_REGEN,
        )


class PackageApiDependentsTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Target package: the package we want to find dependents of.
        self.target_package = Package.objects.create(
            download_url="https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
            type="npm",
            name="lodash",
            version="4.17.21",
        )
        self.target_package.refresh_from_db()

        # Package A depends on the target package.
        self.package_a = Package.objects.create(
            download_url="https://registry.npmjs.org/express/-/express-4.18.2.tgz",
            type="npm",
            name="express",
            version="4.18.2",
        )
        self.package_a.refresh_from_db()
        from packagedb.models import DependentPackage

        DependentPackage.objects.create(
            package=self.package_a,
            purl="pkg:npm/lodash@>=4.0.0",
            scope="runtime",
            is_runtime=True,
            is_optional=False,
        )

        # Package B also depends on the target package (as optional).
        self.package_b = Package.objects.create(
            download_url="https://registry.npmjs.org/webpack/-/webpack-5.88.0.tgz",
            type="npm",
            name="webpack",
            version="5.88.0",
        )
        self.package_b.refresh_from_db()
        DependentPackage.objects.create(
            package=self.package_b,
            purl="pkg:npm/lodash",
            scope="develop",
            is_runtime=False,
            is_optional=True,
        )

        # Package C does NOT depend on the target package.
        self.package_c = Package.objects.create(
            download_url="https://registry.npmjs.org/react/-/react-18.2.0.tgz",
            type="npm",
            name="react",
            version="18.2.0",
        )
        self.package_c.refresh_from_db()
        DependentPackage.objects.create(
            package=self.package_c,
            purl="pkg:npm/scheduler@>=0.20.0",
            scope="runtime",
            is_runtime=True,
            is_optional=False,
        )

    def test_api_package_dependents_action(self):
        response = self.client.get(
            reverse("api:package-dependents", args=[self.target_package.uuid])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(2, response.data["count"])
        result_purls = {r["purl"] for r in response.data["results"]}
        self.assertIn(self.package_a.purl, result_purls)
        self.assertIn(self.package_b.purl, result_purls)
        self.assertNotIn(self.package_c.purl, result_purls)

    def test_api_package_dependents_filter_by_scope(self):
        response = self.client.get(
            reverse("api:package-dependents", args=[self.target_package.uuid]),
            {"scope": "runtime"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data["count"])
        self.assertEqual(self.package_a.purl, response.data["results"][0]["purl"])

    def test_api_package_dependents_filter_by_is_runtime(self):
        response = self.client.get(
            reverse("api:package-dependents", args=[self.target_package.uuid]),
            {"is_runtime": "false"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data["count"])
        self.assertEqual(self.package_b.purl, response.data["results"][0]["purl"])

    def test_api_package_dependents_filter_by_is_optional(self):
        response = self.client.get(
            reverse("api:package-dependents", args=[self.target_package.uuid]),
            {"is_optional": "true"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data["count"])
        self.assertEqual(self.package_b.purl, response.data["results"][0]["purl"])

    def test_api_package_dependents_empty_results(self):
        # react has no dependents
        response = self.client.get(
            reverse("api:package-dependents", args=[self.package_c.uuid])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(0, response.data["count"])

    def test_api_package_dependents_with_namespace(self):
        """Test that dependents lookup works correctly for packages with namespaces."""
        namespaced_package = Package.objects.create(
            download_url="https://repo1.maven.org/org/apache/commons/commons-lang3-3.12.jar",
            type="maven",
            namespace="org.apache.commons",
            name="commons-lang3",
            version="3.12.0",
        )
        namespaced_package.refresh_from_db()

        dependent = Package.objects.create(
            download_url="https://repo1.maven.org/org/example/myapp-1.0.jar",
            type="maven",
            namespace="org.example",
            name="myapp",
            version="1.0",
        )
        dependent.refresh_from_db()
        from packagedb.models import DependentPackage

        DependentPackage.objects.create(
            package=dependent,
            purl="pkg:maven/org.apache.commons/commons-lang3@>=3.0",
            scope="compile",
            is_runtime=True,
            is_optional=False,
        )

        response = self.client.get(
            reverse("api:package-dependents", args=[namespaced_package.uuid])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data["count"])
        self.assertEqual(dependent.purl, response.data["results"][0]["purl"])

    def test_api_package_dependents_no_false_positive_on_similar_names(self):
        """Test that 'lodash' does not match 'lodash-es' dependencies."""
        from packagedb.models import DependentPackage

        # Package D depends on lodash-es (not lodash).
        package_d = Package.objects.create(
            download_url="https://registry.npmjs.org/some-pkg/-/some-pkg-1.0.0.tgz",
            type="npm",
            name="some-pkg",
            version="1.0.0",
        )
        DependentPackage.objects.create(
            package=package_d,
            purl="pkg:npm/lodash-es@4.17.21",
            scope="runtime",
            is_runtime=True,
            is_optional=False,
        )

        response = self.client.get(
            reverse("api:package-dependents", args=[self.target_package.uuid])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        result_purls = {r["purl"] for r in response.data["results"]}
        # Should NOT include package_d which depends on lodash-es.
        self.assertNotIn(package_d.purl, result_purls)
        # Should still include the two legitimate dependents.
        self.assertEqual(2, response.data["count"])


class PackageApiReindexingTestCase(JsonBasedTesting, TestCase):
    test_data_dir = os.path.join(os.path.dirname(__file__), "testfiles")

    def setUp(self):
        package_download_url = "http://anotherexample.com"
        self.package_data = {
            "type": "maven",
            "namespace": "sample",
            "name": "Baz",
            "version": "90.12",
            "qualifiers": "",
            "subpath": "",
            "download_url": package_download_url,
            "filename": "Baz.zip",
            "sha1": "testsha1-3",
            "md5": "testmd5-3",
            "size": 100,
        }
        self.package = Package.objects.create(**self.package_data)
        self.package.refresh_from_db()
        self.scannableuri = ScannableURI.objects.create(
            package=self.package,
            uri=package_download_url,
        )
        self.scannableuri.scan_status = ScannableURI.SCAN_INDEXED
        self.scan_uuid = uuid4()
        self.scannableuri.scan_uuid = self.scan_uuid
        self.scannableuri.scan_error = "error"
        self.scannableuri.index_error = "error"
        self.scan_date = timezone.now()
        self.scannableuri.scan_date = self.scan_date

    def test_reindex_package(self):
        self.assertEqual(1, ScannableURI.objects.all().count())
        response = self.client.get(f"/api/packages/{self.package.uuid}/reindex_package/")
        self.assertEqual(
            "pkg:maven/sample/Baz@90.12 has been queued for reindexing",
            response.data["status"],
        )
        self.assertEqual(2, ScannableURI.objects.all().count())
        new_scannable_uri = ScannableURI.objects.exclude(pk=self.scannableuri.pk).first()
        self.assertEqual(self.package, new_scannable_uri.package)
        self.assertEqual(True, new_scannable_uri.reindex_uri)
        self.assertEqual(100, new_scannable_uri.priority)
        self.assertEqual(None, new_scannable_uri.scan_error)
        self.assertEqual(None, new_scannable_uri.index_error)
        self.assertEqual(None, new_scannable_uri.scan_date)

        # Ensure previous ScannableURI was not modified
        self.assertEqual(False, self.scannableuri.reindex_uri)
        self.assertEqual(0, self.scannableuri.priority)
        self.assertEqual("error", self.scannableuri.scan_error)
        self.assertEqual("error", self.scannableuri.index_error)
        self.assertEqual(self.scan_date, self.scannableuri.scan_date)


class PackageApiPurlFilterTestCase(JsonBasedTesting, TestCase):
    test_data_dir = os.path.join(os.path.dirname(__file__), "testfiles")

    def setUp(self):
        self.package_data1 = {
            "type": "maven",
            "namespace": "org.apache.commons",
            "name": "io",
            "version": "1.3.4",
            "download_url": "http://example1.com",
            "extra_data": json.dumps({"test2": "data2"}),
        }

        self.package_data2 = {
            "type": "maven",
            "namespace": "org.apache.commons",
            "name": "io",
            "version": "2.3.4",
            "download_url": "http://example2.com",
            "extra_data": json.dumps({"test2": "data2"}),
        }

        self.package_data3 = {
            "type": "maven",
            "namespace": "",
            "name": "test",
            "version": "1.0.0",
            "qualifiers": "",
            "package_content": PackageContentType.BINARY,
            "download_url": "https://example.com/test-1.0.0.jar",
        }

        self.package_data4 = {
            "type": "maven",
            "namespace": "",
            "name": "test",
            "version": "1.0.0",
            "qualifiers": "classifier=sources",
            "declared_license_expression": "apache-2.0",
            "copyright": "Copyright (c) example corp.",
            "holder": "example corp.",
            "package_content": PackageContentType.SOURCE_ARCHIVE,
            "download_url": "https://example.com/test-1.0.0-sources.jar",
        }

        self.package1 = Package.objects.create(**self.package_data1)
        self.package2 = Package.objects.create(**self.package_data2)
        self.package3 = Package.objects.create(**self.package_data3)
        self.package4 = Package.objects.create(**self.package_data4)

        self.purl1 = self.package1.package_url
        self.purl2 = self.package2.package_url

        self.missing_purl = "pkg:PYPI/Django_package@1.11.1.dev1"

        self.package_set1 = PackageSet.objects.create()
        self.package_set1.add_to_package_set(self.package1)
        self.package_set1.add_to_package_set(self.package2)

        self.package_set2 = PackageSet.objects.create()
        self.package_set2.add_to_package_set(self.package3)
        self.package_set2.add_to_package_set(self.package4)

        self.client = APIClient()

    def tearDown(self):
        Package.objects.all().delete()

    def _compare_package_results(self, test_package_data, expected_package_data):
        self.assertEqual(test_package_data.get("type"), expected_package_data.get("type"))
        self.assertEqual(test_package_data.get("namespace"), expected_package_data.get("namespace"))
        self.assertEqual(test_package_data.get("name"), expected_package_data.get("name"))
        self.assertEqual(test_package_data.get("version"), expected_package_data.get("version"))
        self.assertEqual(
            test_package_data.get("download_url"), expected_package_data.get("download_url")
        )
        self.assertEqual(
            test_package_data.get("extra_data"), expected_package_data.get("extra_data", {})
        )

    def test_package_api_purl_filter_by_query_param_invalid_purl(self):
        response = self.client.get("/api/packages/?purl={}".format("11111"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(0, response.data.get("count"))

    def test_package_api_purl_filter_by_query_param_no_value(self):
        response = self.client.get("/api/packages/?purl={}".format(""))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(4, response.data.get("count"))

    def test_package_api_purl_filter_by_query_param_non_existant_purl(self):
        response = self.client.get(f"/api/packages/?purl={self.missing_purl}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(0, response.data.get("count"))

    def test_package_api_purl_filter_by_query_param_no_version(self):
        response = self.client.get(
            "/api/packages/?purl={}".format("pkg:maven/org.apache.commons/io")
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(2, response.data.get("count"))

    def test_package_api_purl_filter_by_query_param1(self):
        response = self.client.get(f"/api/packages/?purl={self.purl1}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data.get("count"))
        test_package_data = response.data.get("results")[0]
        self._compare_package_results(test_package_data, self.package_data1)

    def test_package_api_purl_filter_by_query_param2(self):
        response = self.client.get(f"/api/packages/?purl={self.purl2}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data.get("count"))
        test_package_data = response.data.get("results")[0]
        self._compare_package_results(test_package_data, self.package_data2)

    def test_package_api_purl_filter_by_both_query_params(self):
        response = self.client.get(f"/api/packages/?purl={self.purl1}&purl={self.purl2}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(2, response.data.get("count"))

        test_package_data = response.data.get("results")[0]
        self._compare_package_results(test_package_data, self.package_data1)

        test_package_data = response.data.get("results")[1]
        self._compare_package_results(test_package_data, self.package_data2)

    def test_package_api_purl_filter_by_two_purl_values_on_multiple_packages(self):
        # extra test package
        Package.objects.create(
            download_url="https://extra-pkg.com/download",
            type="generic",
            name="extra-name",
            version="2.2.2",
        )

        response = self.client.get(f"/api/packages/?purl={self.purl1}&purl={self.purl2}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(2, response.data.get("count"))

        test_package_data = response.data.get("results")[0]
        self._compare_package_results(test_package_data, self.package_data1)

        test_package_data = response.data.get("results")[1]
        self._compare_package_results(test_package_data, self.package_data2)

    def test_package_api_purl_filter_by_one_purl_multiple_params(self):
        response = self.client.get(f"/api/packages/?purl={self.purl1}&purl={self.missing_purl}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(1, response.data.get("count"))

        test_package_data = response.data.get("results")[0]
        self._compare_package_results(test_package_data, self.package_data1)

    def test_package_api_purl_filter_by_multiple_blank_purl(self):
        response = self.client.get("/api/packages/?purl={}&purl={}".format("", ""))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(4, response.data.get("count"))

    def test_package_api_get_enhanced_package(self):
        response = self.client.get(
            reverse("api:package-get-enhanced-package-data", args=[self.package3.uuid])
        )
        result = response.data
        expected = self.get_test_loc("api/enhanced_package.json")
        self.check_expected_results(
            result, expected, fields_to_remove=["package_sets"], regen=FIXTURES_REGEN
        )

    def test_package_api_filter_by_package_content(self):
        response = self.client.get(f"/api/packages/?package_content={PackageContentType.BINARY}")
        self.assertEqual(1, response.data.get("count"))
        test_package_data = response.data.get("results")[0]
        self._compare_package_results(test_package_data, self.package_data3)

    def test_package_api_sort_by_package_content(self):
        response = self.client.get("/api/packages/?sort=package_content")
        self.assertEqual(4, response.data.get("count"))
        test_package_data = response.data.get("results")[0]
        self._compare_package_results(test_package_data, self.package_data4)

        test_package_data = response.data.get("results")[1]
        self._compare_package_results(test_package_data, self.package_data3)


class CollectApiTestCase(JsonBasedTesting, TestCase):
    test_data_dir = os.path.join(os.path.dirname(__file__), "testfiles")

    def setUp(self):
        self.package_download_url = "http://anotherexample.com"
        self.package_data = {
            "type": "maven",
            "namespace": "sample",
            "name": "Baz",
            "version": "90.12",
            "qualifiers": "",
            "subpath": "",
            "download_url": self.package_download_url,
            "filename": "Baz.zip",
            "sha1": "testsha1-3",
            "md5": "testmd5-3",
            "size": 100,
        }
        self.package = Package.objects.create(**self.package_data)
        self.scannableuri = ScannableURI.objects.create(
            package=self.package,
            uri=self.package_download_url,
        )
        self.scannableuri.scan_status = ScannableURI.SCAN_INDEX_FAILED
        self.scan_uuid = uuid4()
        self.scannableuri.scan_uuid = self.scan_uuid
        self.scannableuri.scan_error = "error"
        self.scannableuri.index_error = "error"
        self.scan_request_date = timezone.now()
        self.scannableuri.scan_request_date = self.scan_request_date

        self.package_download_url2 = "http://somethingelse.org"
        self.package_data2 = {
            "type": "npm",
            "namespace": "example",
            "name": "bar",
            "version": "56.78",
            "qualifiers": "",
            "subpath": "",
            "download_url": self.package_download_url2,
            "filename": "Bar.zip",
            "sha1": "testsha1-2",
            "md5": "testmd5-2",
            "size": 100,
        }
        self.package2 = Package.objects.create(**self.package_data2)
        self.scannableuri2 = ScannableURI.objects.create(
            package=self.package2,
            uri=self.package_download_url2,
        )
        self.scannableuri2.scan_status = ScannableURI.SCAN_INDEX_FAILED
        self.scan_uuid2 = uuid4()
        self.scannableuri2.scan_uuid = self.scan_uuid2
        self.scannableuri2.scan_error = "error"
        self.scannableuri2.index_error = "error"
        self.scan_request_date2 = timezone.now()
        self.scannableuri2.scan_request_date = self.scan_request_date2

        self.package_download_url3 = "http://clone.org/clone1.zip"
        self.package_data3 = {
            "type": "pypi",
            "namespace": "",
            "name": "clone",
            "version": "1",
            "qualifiers": "",
            "subpath": "",
            "download_url": self.package_download_url3,
            "filename": "clone1.zip",
            "sha1": "clone1",
            "md5": "",
            "size": 100,
        }
        self.package3 = Package.objects.create(**self.package_data3)

        self.package_download_url4 = "http://clone.org/clone1-src.zip"
        self.package_data4 = {
            "type": "pypi",
            "namespace": "",
            "name": "clone",
            "version": "1",
            "qualifiers": "package=src",
            "subpath": "",
            "download_url": self.package_download_url4,
            "filename": "clone1-src.zip",
            "sha1": "clone1-src",
            "md5": "",
            "size": 50,
        }
        self.package4 = Package.objects.create(**self.package_data4)

        self.package_download_url5 = "http://clone.org/clone1-all.zip"
        self.package_data5 = {
            "type": "pypi",
            "namespace": "",
            "name": "clone",
            "version": "1",
            "qualifiers": "package=all",
            "subpath": "",
            "download_url": self.package_download_url5,
            "filename": "clone1-all.zip",
            "sha1": "clone1-all",
            "md5": "",
            "size": 25,
        }
        self.package5 = Package.objects.create(**self.package_data5)

    def test_package_live(self):
        purl_str = "pkg:maven/org.apache.twill/twill-core@0.12.0"
        download_url = "https://repo1.maven.org/maven2/org/apache/twill/twill-core/0.12.0/twill-core-0.12.0.jar"
        sources_download_url = "https://repo1.maven.org/maven2/org/apache/twill/twill-core/0.12.0/twill-core-0.12.0-sources.jar"

        self.assertEqual(0, Package.objects.filter(download_url=download_url).count())
        self.assertEqual(0, Package.objects.filter(download_url=sources_download_url).count())
        response = self.client.get(f"/api/collect/?purl={purl_str}")
        self.assertEqual(1, Package.objects.filter(download_url=download_url).count())
        self.assertEqual(1, Package.objects.filter(download_url=sources_download_url).count())
        expected = self.get_test_loc("api/twill-core-0.12.0.json")
        results = response.data
        self.assertEqual(2, len(results))

        # remove fields
        for result in results:
            result.pop("url")

        # sort by filename
        results = sorted(results, key=lambda x: x["filename"])

        fields_to_remove = ["uuid", "resources", "package_sets", "history"]
        self.check_expected_results(
            results, expected, fields_to_remove=fields_to_remove, regen=FIXTURES_REGEN
        )

        # Ensure that the created ScannableURI objects have a priority of 100
        package = Package.objects.get(download_url=download_url)
        source_package = Package.objects.get(download_url=sources_download_url)
        package_scannable_uri = ScannableURI.objects.get(package=package)
        source_package_scannable_uri = ScannableURI.objects.get(package=source_package)
        self.assertEqual(100, package_scannable_uri.priority)
        self.assertEqual(100, source_package_scannable_uri.priority)

    def test_package_live_works_with_purl2vcs(self):
        purl = "pkg:maven/org.elasticsearch.plugin/elasticsearch-scripting-painless-spi@6.8.15"
        download_url = "https://repo1.maven.org/maven2/org/elasticsearch/plugin/elasticsearch-scripting-painless-spi/6.8.15/elasticsearch-scripting-painless-spi-6.8.15.jar"
        sources_download_url = "https://repo1.maven.org/maven2/org/elasticsearch/plugin/elasticsearch-scripting-painless-spi/6.8.15/elasticsearch-scripting-painless-spi-6.8.15-sources.jar"

        self.assertEqual(0, Package.objects.filter(download_url=download_url).count())
        self.assertEqual(0, Package.objects.filter(download_url=sources_download_url).count())
        response = self.client.get(f"/api/collect/?purl={purl}")
        self.assertEqual(1, Package.objects.filter(download_url=download_url).count())
        self.assertEqual(1, Package.objects.filter(download_url=sources_download_url).count())
        expected = self.get_test_loc("api/elasticsearch-scripting-painless-spi-6.8.15.json")

        self.assertEqual(2, len(response.data))
        result = response.data[0]

        # remove fields
        result.pop("url")
        fields_to_remove = ["uuid", "resources", "package_sets", "history"]

        self.check_expected_results(
            result, expected, fields_to_remove=fields_to_remove, regen=FIXTURES_REGEN
        )

    def test_collect_sort(self):
        purl_str = "pkg:pypi/clone@1"
        response = self.client.get(f"/api/collect/?purl={purl_str}&sort=size")
        for i, package_data in enumerate(response.data[1:], start=1):
            prev_package_data = response.data[i - 1]
            self.assertTrue(prev_package_data["size"] < package_data["size"])

        response = self.client.get(f"/api/collect/?purl={purl_str}&sort=-size")
        for i, package_data in enumerate(response.data[1:], start=1):
            prev_package_data = response.data[i - 1]
            self.assertTrue(prev_package_data["size"] > package_data["size"])

    def test_package_api_index_packages_endpoint(self):
        priority_resource_uris_count = PriorityResourceURI.objects.all().count()
        self.assertEqual(0, priority_resource_uris_count)
        packages = [
            {"purl": "pkg:maven/ch.qos.reload4j/reload4j@1.2.24"},
            {"purl": "pkg:maven/com.esotericsoftware.kryo/kryo@2.24.0"},
            {"purl": "pkg:bitbucket/example/example@1.0.0"},
        ]
        data = {"packages": packages}
        response = self.client.post(
            "/api/collect/index_packages/", data=data, content_type="application/json"
        )
        self.assertEqual(2, response.data["queued_packages_count"])
        expected_queued_packages = [
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.24",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.24.0",
        ]
        self.assertEqual(sorted(expected_queued_packages), sorted(response.data["queued_packages"]))
        self.assertEqual(0, response.data["unqueued_packages_count"])
        self.assertEqual([], response.data["unqueued_packages"])
        self.assertEqual(1, response.data["unsupported_packages_count"])
        expected_unsupported_packages = ["pkg:bitbucket/example/example@1.0.0"]
        self.assertEqual(expected_unsupported_packages, response.data["unsupported_packages"])
        priority_resource_uris_count = PriorityResourceURI.objects.all().count()
        self.assertEqual(2, priority_resource_uris_count)

        # Ensure that we don't add the same packages to the queue if they have
        # not yet been processed
        purls = [
            {"purl": "pkg:maven/ch.qos.reload4j/reload4j@1.2.24"},
            {"purl": "pkg:maven/com.esotericsoftware.kryo/kryo@2.24.0"},
            {"purl": "pkg:bitbucket/example/example@1.0.0"},
        ]
        data = {"packages": purls}
        response = self.client.post(
            "/api/collect/index_packages/", data=data, content_type="application/json"
        )
        self.assertEqual(0, response.data["queued_packages_count"])
        self.assertEqual([], response.data["queued_packages"])
        self.assertEqual(0, response.data["requeued_packages_count"])
        self.assertEqual([], response.data["requeued_packages"])
        self.assertEqual(2, response.data["unqueued_packages_count"])
        expected_unqueued_packages = [
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.24",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.24.0",
        ]
        self.assertEqual(
            sorted(expected_unqueued_packages),
            sorted(response.data["unqueued_packages"]),
        )
        self.assertEqual(1, response.data["unsupported_packages_count"])
        expected_unsupported_packages = ["pkg:bitbucket/example/example@1.0.0"]
        self.assertEqual(expected_unsupported_packages, response.data["unsupported_packages"])

        bad_data = {"does-not-exist": "dne"}
        response = self.client.post(
            "/api/collect/index_packages/",
            data=bad_data,
            content_type="application/json",
        )
        expected_errors = {"packages": ["This field is required."]}
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response.status_code)
        self.assertEqual(expected_errors, response.data["errors"])

    @mock.patch("packagedb.api.get_all_versions")
    def test_package_api_index_packages_endpoint_with_vers(self, mock_get_all_versions):
        priority_resource_uris_count = PriorityResourceURI.objects.all().count()
        self.assertEqual(0, priority_resource_uris_count)
        packages = [
            {
                "purl": "pkg:maven/ch.qos.reload4j/reload4j",
                "vers": "vers:maven/>=1.2.18.2|<=1.2.23",
            },
        ]
        data = {"packages": packages}

        mock_get_all_versions.return_value = [
            MavenVersion("1.2.18.0"),
            MavenVersion("1.2.18.1"),
            MavenVersion("1.2.18.2"),
            MavenVersion("1.2.18.3"),
            MavenVersion("1.2.18.4"),
            MavenVersion("1.2.18.5"),
            MavenVersion("1.2.19"),
            MavenVersion("1.2.20"),
            MavenVersion("1.2.21"),
            MavenVersion("1.2.22"),
            MavenVersion("1.2.23"),
            MavenVersion("1.2.24"),
            MavenVersion("1.2.25"),
        ]

        response = self.client.post(
            "/api/collect/index_packages/", data=data, content_type="application/json"
        )
        self.assertEqual(9, response.data["queued_packages_count"])

        expected_queued_packages = [
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.2",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.3",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.4",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.5",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.19",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.20",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.21",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.22",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.23",
        ]
        self.assertEqual(sorted(expected_queued_packages), sorted(response.data["queued_packages"]))
        self.assertEqual(0, response.data["requeued_packages_count"])
        self.assertEqual([], response.data["requeued_packages"])
        self.assertEqual(0, response.data["unqueued_packages_count"])
        self.assertEqual([], response.data["unqueued_packages"])
        self.assertEqual(0, response.data["unsupported_packages_count"])
        priority_resource_uris_count = PriorityResourceURI.objects.all().count()
        self.assertEqual(9, priority_resource_uris_count)

    @mock.patch("packagedb.api.get_all_versions")
    def test_package_api_index_packages_endpoint_all_version_index(self, mock_get_all_versions):
        priority_resource_uris_count = PriorityResourceURI.objects.all().count()
        self.assertEqual(0, priority_resource_uris_count)
        packages = [
            {
                "purl": "pkg:maven/ch.qos.reload4j/reload4j",
            },
        ]
        data = {"packages": packages}

        mock_get_all_versions.return_value = [
            MavenVersion("1.2.18.0"),
            MavenVersion("1.2.18.1"),
            MavenVersion("1.2.18.2"),
            MavenVersion("1.2.18.3"),
            MavenVersion("1.2.18.4"),
            MavenVersion("1.2.18.5"),
            MavenVersion("1.2.19"),
            MavenVersion("1.2.20"),
            MavenVersion("1.2.21"),
            MavenVersion("1.2.22"),
            MavenVersion("1.2.23"),
            MavenVersion("1.2.24"),
            MavenVersion("1.2.25"),
        ]

        response = self.client.post(
            "/api/collect/index_packages/", data=data, content_type="application/json"
        )
        self.assertEqual(13, response.data["queued_packages_count"])

        expected_queued_packages = [
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.0",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.1",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.2",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.3",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.4",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.18.5",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.19",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.20",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.21",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.22",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.23",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.24",
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.25",
        ]
        self.assertEqual(sorted(expected_queued_packages), sorted(response.data["queued_packages"]))
        self.assertEqual(0, response.data["requeued_packages_count"])
        self.assertEqual([], response.data["requeued_packages"])
        self.assertEqual(0, response.data["unqueued_packages_count"])
        self.assertEqual([], response.data["unqueued_packages"])
        self.assertEqual(0, response.data["unsupported_packages_count"])
        self.assertEqual([], response.data["unsupported_packages"])
        priority_resource_uris_count = PriorityResourceURI.objects.all().count()
        self.assertEqual(13, priority_resource_uris_count)

    def test_reindex_packages_bulk(self):
        self.assertEqual(2, ScannableURI.objects.all().count())

        self.assertEqual(False, self.scannableuri.reindex_uri)
        self.assertEqual(0, self.scannableuri.priority)
        self.assertEqual(self.scan_uuid, self.scannableuri.scan_uuid)
        self.assertEqual("error", self.scannableuri.scan_error)
        self.assertEqual("error", self.scannableuri.index_error)
        self.assertEqual(self.scan_request_date, self.scannableuri.scan_request_date)
        self.assertEqual(ScannableURI.SCAN_INDEX_FAILED, self.scannableuri.scan_status)

        self.assertEqual(False, self.scannableuri2.reindex_uri)
        self.assertEqual(0, self.scannableuri2.priority)
        self.assertEqual(self.scan_uuid2, self.scannableuri2.scan_uuid)
        self.assertEqual("error", self.scannableuri2.scan_error)
        self.assertEqual("error", self.scannableuri2.index_error)
        self.assertEqual(self.scan_request_date2, self.scannableuri2.scan_request_date)
        self.assertEqual(ScannableURI.SCAN_INDEX_FAILED, self.scannableuri2.scan_status)

        packages = [
            # Existing package
            {
                "purl": "pkg:maven/sample/Baz@90.12",
            },
            {
                "purl": "pkg:npm/example/bar@56.78",
            },
            # NOt in DB and unsupported
            {
                "purl": "pkg:bower/does/not-exist@1",
            },
        ]
        data = {"packages": packages, "reindex": True}

        existing_purls = [
            "pkg:maven/sample/Baz@90.12",
            "pkg:npm/example/bar@56.78",
        ]

        unsupported_purls = [
            "pkg:bower/does/not-exist@1",
        ]

        response = self.client.post(
            "/api/collect/index_packages/", data=data, content_type="application/json"
        )

        self.assertEqual(2, response.data["requeued_packages_count"])
        self.assertListEqual(sorted(existing_purls), sorted(response.data["requeued_packages"]))

        self.assertEqual(1, response.data["unsupported_packages_count"])
        self.assertListEqual(unsupported_purls, response.data["unsupported_packages"])

        self.assertEqual(0, response.data["queued_packages_count"])
        self.assertEqual([], response.data["queued_packages"])
        self.assertEqual(0, response.data["unqueued_packages_count"])
        self.assertEqual([], response.data["unqueued_packages"])

        self.assertEqual(4, ScannableURI.objects.all().count())
        new_scannable_uris = ScannableURI.objects.exclude(
            pk__in=[self.scannableuri.pk, self.scannableuri2.pk]
        )
        self.assertEqual(2, new_scannable_uris.count())

        for scannable_uri in new_scannable_uris:
            self.assertEqual(True, scannable_uri.reindex_uri)
            self.assertEqual(100, scannable_uri.priority)
            self.assertEqual(ScannableURI.SCAN_NEW, scannable_uri.scan_status)
            self.assertEqual(None, scannable_uri.scan_error)
            self.assertEqual(None, scannable_uri.index_error)
            self.assertEqual(None, scannable_uri.scan_date)

    def test_package_api_index_packages_priority(self):
        priority_resource_uris_count = PriorityResourceURI.objects.all().count()
        self.assertEqual(0, priority_resource_uris_count)
        packages = [
            {"purl": "pkg:maven/ch.qos.reload4j/reload4j@1.2.24"},
            {"purl": "pkg:maven/com.esotericsoftware.kryo/kryo"},
        ]
        data = {"packages": packages}
        response = self.client.post(
            "/api/collect/index_packages/", data=data, content_type="application/json"
        )
        self.assertEqual(14, response.data["queued_packages_count"])
        expected_kryo_packages = [
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.10",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.12",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.14",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.16",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.17",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.19",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.20",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.21",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.21.1",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.22",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.23.0",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.23.1",
            "pkg:maven/com.esotericsoftware.kryo/kryo@2.24.0",
        ]
        expected_queued_packages = expected_kryo_packages + [
            "pkg:maven/ch.qos.reload4j/reload4j@1.2.24"
        ]
        self.assertEqual(sorted(expected_queued_packages), sorted(response.data["queued_packages"]))

        priority_resource_uri = PriorityResourceURI.objects.get(
            package_url="pkg:maven/ch.qos.reload4j/reload4j@1.2.24"
        )
        self.assertEqual(100, priority_resource_uri.priority)

        for purl in expected_kryo_packages:
            priority_resource_uri = PriorityResourceURI.objects.get(package_url=purl)
            self.assertEqual(0, priority_resource_uri.priority)

    def test_collect_errors(self):
        invalid_purl = "pkg:asdf1"
        response = self.client.get(f"/api/collect/?purl={invalid_purl}")
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response.status_code)
        expected_status = {
            "purl": [
                "purl validation error: purl is missing the required type component: 'pkg:asdf1'."
            ]
        }
        self.assertEqual(expected_status, response.data["errors"])

        unhandled_purl = "pkg:does-not-exist/does-not-exist@1.0"
        response = self.client.get(f"/api/collect/?purl={unhandled_purl}")
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response.status_code)
        expected_status = f"cannot fetch Package data for {unhandled_purl}: no available handler"
        self.assertEqual(expected_status, response.data["status"])

        purl_str = "pkg:maven/does-not-exist@1.0"
        response = self.client.get(f"/api/collect/?purl={purl_str}")
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response.status_code)
        expected_status = (
            "error(s) occurred when fetching metadata for pkg:maven/does-not-exist@1.0: "
            "Package does not exist on maven: pkg:maven/does-not-exist@1.0\n"
            "Package does not exist on maven: pkg:maven/does-not-exist@1.0?classifier=sources\n"
        )
        self.assertEqual(expected_status, response.data["status"])


class ResourceApiTestCase(TestCase):
    def setUp(self):
        self.package_data = {
            "type": "generic",
            "namespace": "generic",
            "name": "Foo",
            "version": "12.34",
            "qualifiers": "test_qual=qual",
            "subpath": "test_subpath",
            "download_url": "http://example.com",
            "filename": "Foo.zip",
            "sha1": "testsha1",
            "md5": "testmd5",
            "size": 101,
        }
        self.package = Package.objects.create(**self.package_data)
        self.package.refresh_from_db()

        self.resource1 = Resource.objects.create(
            path="foo", name="foo", sha1="sha1-1", md5="md5-1", package=self.package
        )
        self.resource1.refresh_from_db()
        self.resource2 = Resource.objects.create(
            path="foo/bar", name="bar", sha1="sha1-2", md5="md5-2", package=self.package
        )
        self.resource2.refresh_from_db()

    def test_api_resource_checksum_filter(self):
        filters = f"?md5={self.resource1.md5}&md5={self.resource2.md5}"
        response = self.client.get(f"/api/resources/{filters}")
        self.assertEqual(2, response.data["count"])
        names = sorted([result.get("name") for result in response.data["results"]])
        expected_names = sorted(
            [
                self.resource1.name,
                self.resource2.name,
            ]
        )
        self.assertEqual(expected_names, names)

        filters = f"?sha1={self.resource1.sha1}&sha1={self.resource2.sha1}"
        response = self.client.get(f"/api/resources/{filters}")
        self.assertEqual(2, response.data["count"])
        names = sorted([result.get("name") for result in response.data["results"]])
        expected_names = sorted(
            [
                self.resource1.name,
                self.resource2.name,
            ]
        )
        self.assertEqual(expected_names, names)


class PackageUpdateSetTestCase(TestCase):
    def setUp(self):
        self.package_data = {
            "type": "npm",
            "namespace": "",
            "name": "foobar",
            "version": "1.1.0",
            "qualifiers": "",
            "subpath": "",
            "download_url": "",
            "filename": "Foo.zip",
            "sha1": "testsha1",
            "md5": "testmd5",
            "size": 101,
            "package_content": 1,
        }
        self.package = Package.objects.create(**self.package_data)
        self.package.refresh_from_db()
        self.package_set = PackageSet.objects.create()
        self.new_package_set_uuid = self.package_set.uuid

    def test_api_purl_updation(self):
        data = {
            "purls": [{"purl": "pkg:npm/hologram@1.1.0", "content_type": "CURATION"}],
            "uuid": str(self.new_package_set_uuid),
        }

        response = self.client.post(
            "/api/update_packages/", data=data, content_type="application/json"
        )

        expected = [{"purl": "pkg:npm/hologram@1.1.0", "update_status": "Updated"}]

        self.assertEqual(expected, response.data)

    def test_api_purl_updation_existing_package(self):
        data = {
            "purls": [{"purl": "pkg:npm/foobar@1.1.0", "content_type": "PATCH"}],
            "uuid": str(self.new_package_set_uuid),
        }

        expected = [{"purl": "pkg:npm/foobar@1.1.0", "update_status": "Already Exists"}]

        response = self.client.post(
            "/api/update_packages/", data=data, content_type="application/json"
        )

        self.assertEqual(expected, response.data)

    def test_api_purl_updation_non_existing_uuid(self):
        data = {
            "purls": [{"purl": "pkg:npm/foobar@1.1.0", "content_type": "SOURCE_REPO"}],
            "uuid": "ac9c36f4-a1ed-4824-8448-c6ed8f1da71d",
        }

        expected = {
            "update_status": "No Package Set found for ac9c36f4-a1ed-4824-8448-c6ed8f1da71d"
        }

        response = self.client.post(
            "/api/update_packages/", data=data, content_type="application/json"
        )

        self.assertEqual(expected, response.data)

    def test_api_purl_updation_without_uuid(self):
        data = {"purls": [{"purl": "pkg:npm/jammy@1.1.9", "content_type": "BINARY"}]}

        expected = [{"purl": "pkg:npm/jammy@1.1.9", "update_status": "Updated"}]

        response = self.client.post(
            "/api/update_packages/", data=data, content_type="application/json"
        )

        self.assertEqual(expected, response.data)

    def test_api_purl_validation_empty_request(self):
        data = {}
        response = self.client.post(
            "/api/update_packages/", data=data, content_type="application/json"
        )

        expected = {"errors": {"purls": ["This field is required."]}}

        self.assertAlmostEqual(expected, response.data)


class PurlValidateApiTestCase(TestCase):
    def setUp(self):
        self.package_data = {
            "type": "npm",
            "namespace": "",
            "name": "foobar",
            "version": "1,1.0",
            "qualifiers": "",
            "subpath": "",
            "download_url": "",
            "filename": "Foo.zip",
            "sha1": "testsha1",
            "md5": "testmd5",
            "size": 101,
        }
        self.package = Package.objects.create(**self.package_data)
        self.package.refresh_from_db()

    def test_api_purl_validation(self):
        data1 = {
            "purl": "pkg:npm/foobar@1.1.0",
            "check_existence": True,
        }
        response1 = self.client.get("/api/validate/", data=data1)

        data2 = {
            "purl": "pkg:npm/?foobar@1.1.0",
            "check_existence": True,
        }
        response2 = self.client.get("/api/validate/", data=data2)

        self.assertEqual(True, response1.data["valid"])
        self.assertEqual(True, response1.data["exists"])
        self.assertEqual(
            "The provided Package URL is valid, and the package exists in the upstream repo.",
            response1.data["message"],
        )
        self.assertEqual(status.HTTP_200_OK, response1.status_code)

        self.assertEqual(False, response2.data["valid"])
        self.assertEqual("The provided Package-URL is not valid.", response2.data["message"])
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response2.status_code)

    def test_api_purl_validation_unsupported_package_type(self):
        data1 = {
            "purl": "pkg:random/foobar@1.1.0",
            "check_existence": True,
        }
        response1 = self.client.get("/api/validate/", data=data1)

        self.assertEqual(True, response1.data["valid"])
        self.assertEqual(
            "The provided Package-URL is valid, but `check_existence` is not supported for this package type.",
            response1.data["message"],
        )
        self.assertEqual(None, response1.data["exists"])

    def test_api_purl_validation_empty_request(self):
        data1 = {}
        response1 = self.client.get("/api/validate/", data=data1)

        data2 = {
            "does-not-exist": "dne",
        }
        response2 = self.client.get("/api/validate/", data=data2)

        expected = {"errors": {"purl": ["This field is required."]}}

        self.assertAlmostEqual(expected, response1.data)
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response1.status_code)

        self.assertAlmostEqual(expected, response2.data)
        self.assertEqual(status.HTTP_400_BAD_REQUEST, response2.status_code)


class PackageWatchTestCase(TestCase):
    @mock.patch("packagedb.models.PackageWatch.create_new_job")
    def setUp(self, mock_create_new_job):
        mock_create_new_job.return_value = None

        self.watch = PackageWatch.objects.create(package_url="pkg:npm/foobar")

    def test_api_package_watch_get(self):
        response1 = self.client.get("/api/watch/pkg:npm/foobar/")
        expected = {
            "url": "http://testserver/api/watch/pkg:npm/foobar/",
            "package_url": "pkg:npm/foobar",
            "is_active": True,
            "depth": 3,
            "watch_interval": 7,
            "creation_date": None,
            "last_watch_date": None,
            "watch_error": None,
            "schedule_work_id": None,
        }
        result = response1.json()
        result["creation_date"] = None

        self.assertDictEqual(expected, result)

    @mock.patch("packagedb.models.PackageWatch.create_new_job")
    def test_api_package_watch_post(self, mock_create_new_job):
        mock_create_new_job.return_value = None
        data = {"package_url": "pkg:npm/foobar2"}

        response1 = self.client.post("/api/watch/", data=data, content_type="application/json")
        expected = {
            "package_url": "pkg:npm/foobar2",
            "depth": 3,
            "watch_interval": 7,
            "is_active": True,
        }
        result = response1.json()

        self.assertDictEqual(expected, result)

    @mock.patch("packagedb.models.PackageWatch.create_new_job")
    def test_api_package_watch_post_with_duplicate_purl(self, mock_create_new_job):
        mock_create_new_job.return_value = None
        data = {"package_url": "pkg:npm/foobar"}

        response1 = self.client.post("/api/watch/", data=data, content_type="application/json")
        expected = {"package_url": ["package watch with this package url already exists."]}

        result = response1.json()

        self.assertEqual(status.HTTP_400_BAD_REQUEST, response1.status_code)
        self.assertDictEqual(expected, result)

    @mock.patch("packagedb.models.PackageWatch.create_new_job")
    def test_api_package_watch_patch(self, mock_create_new_job):
        mock_create_new_job.return_value = None
        data = {"depth": 3, "watch_interval": 1, "is_active": False}

        response1 = self.client.patch(
            "/api/watch/pkg:npm/foobar/", data=data, content_type="application/json"
        )
        self.assertEqual(status.HTTP_200_OK, response1.status_code)

        response2 = self.client.get("/api/watch/pkg:npm/foobar/")
        expected = {
            "url": "http://testserver/api/watch/pkg:npm/foobar/",
            "package_url": "pkg:npm/foobar",
            "is_active": False,
            "depth": 3,
            "watch_interval": 1,
            "creation_date": None,
            "last_watch_date": None,
            "watch_error": None,
            "schedule_work_id": None,
        }
        result = response2.json()
        result["creation_date"] = None

        self.assertDictEqual(expected, result)

    def test_api_package_watch_put_not_allowed(self):
        data = {"depth": 3, "watch_interval": 1, "is_active": False}

        response1 = self.client.put(
            "/api/watch/pkg:npm/foobar/", data=data, content_type="application/json"
        )

        self.assertEqual(status.HTTP_405_METHOD_NOT_ALLOWED, response1.status_code)


class ToGolangPurlTestCase(TestCase):
    def test_to_golang_purl(self):
        response = self.client.get(
            "/api/to_purl/go",
            data={"go_package": "github.com/gorilla/mux@v1.7.3"},
            follow=True,
        )
        expected = "`@` is not supported either in import or go.mod string"
        self.assertEqual(expected, response.data["errors"])

        response = self.client.get(
            "/api/to_purl/go",
            data={"go_package": "github.com/gorilla/mux v1.7.3"},
            follow=True,
        )
        expected = "pkg:golang/github.com/gorilla/mux@v1.7.3"
        self.assertEqual(expected, response.data["package_url"])


class PackageActivityAPITestCase(JsonBasedTesting, TestCase):
    def setUp(self):
        self.data = {
            "@context": [
                "https://www.w3.org/ns/activitystreams",
                "https://www.aboutcode.org/ns/federatedcode",
            ],
            "type": "Create",
            "actor": {
                "id": "https://127.0.0.1:8000/api/v0/purls/@pkg:npm/atlasboard/",
                "type": "Package",
                "name": "root",
                "purl": "pkg:npm/atlasboard",
                "inbox": "https://127.0.0.1:8000/api/v0/purls/@pkg:npm/atlasboard/inbox",
                "outbox": "https://127.0.0.1:8000/api/v0/purls/@pkg:npm/atlasboard/outbox",
                "followers": "https://127.0.0.1:8000/api/v0/purls/@pkg:npm/atlasboard/followers/",
                "publicKey": {
                    "id": "https://127.0.0.1:8000/api/v0/purls/@pkg:npm/atlasboard/",
                    "owner": "https://127.0.0.1:8000/api/v0/users/@root",
                    "publicKeyPem": "-----BEGIN PUBLIC KEY-----...-----END PUBLIC KEY-----",
                },
            },
            "object": {
                "id": "https://127.0.0.1:8000/notes/f9d10718-c6a2-4414-a96c-6cfcafe17be9",
                "type": "Note",
                "author": "pkg:npm/atlasboard@127.0.0.1:8000",
                "content": "purl: pkg:npm/atlasboard@1.1.11\nscans:\n  - tool: pkg:pypi/scancode-toolkit\n    file_name: scancodeio.json\n",
                "update_date": "2024-12-19 10:49:26.201915+00:00",
            },
            "to": [],
            "cc": "https://www.w3.org/ns/activitystreams#Public",
        }
        self.client = APIClient()

    def test_api_package_activity_listener_inbox_endpoint(self):
        response = self.client.post("/api/users/@purldb/inbox", data=self.data, format="json")
        self.assertEqual(status.HTTP_200_OK, response.status_code)

    def test_api_package_activity_creation(self):
        package_activity_count = PackageActivity.objects.count()
        self.assertEqual(0, package_activity_count)

        response = self.client.post("/api/users/@purldb/inbox", data=self.data, format="json")
        self.assertEqual(status.HTTP_200_OK, response.status_code)

        package_activity_count = PackageActivity.objects.count()
        self.assertEqual(1, package_activity_count)

    def test_api_package_activity_endpoint(self):
        response = self.client.post("/api/users/@purldb/inbox", data=self.data, format="json")
        self.assertEqual(status.HTTP_200_OK, response.status_code)

        package_activity = self.client.get("/api/package_activity/")
        self.assertEqual(1, package_activity.data.get("count"))


class PackageHealthMetricsAPITestCase(TransactionTestCase):
    def setUp(self):
        self.client = APIClient()
        self.npm_package = Package.objects.create(
            type="npm",
            name="lodash",
            version="",
            download_url="https://registry.npmjs.org/lodash",
            package_content=PackageContentType.BASE_PACKAGE,
        )
        self.source_package = Package.objects.create(
            type="github",
            namespace="lodash",
            name="lodash",
            version="",
            download_url="https://github.com/lodash/lodash.git",
            package_content=PackageContentType.SOURCE_BASE_PACKAGE,
            vcs_url="https://github.com/lodash/lodash.git",
        )
        from packagedb.models import PackageSet

        package_set = PackageSet.objects.create()
        package_set.add_to_package_set(self.npm_package)
        package_set.add_to_package_set(self.source_package)

        self.purl = "pkg:npm/lodash"
        self.latest_version = "4.17.21"
        self.endpoint = reverse("api:health-list")
        self.tarball_url = "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz"
        self.vcs_url = "https://github.com/lodash/lodash.git"

    def _sync_health_processing(self):
        # Health resolution is synchronous; keep a no-op patch for older test shape.
        from contextlib import nullcontext

        return nullcontext()

    def _mock_latest_version(self):
        return mock.patch(
            "packagedb.package_health.get_latest_npm_version",
            return_value=self.latest_version,
        )

    def _mock_fetchcode_vcs_url(self, vcs_url=None):
        return mock.patch(
            "purl2vcs.find_source_repo.get_vcs_url_from_fetchcode",
            return_value=vcs_url if vcs_url is not None else self.vcs_url,
        )

    def _mock_version_tag_and_commit(self):
        def fake_tag_and_commit(version, source_purls):
            if not source_purls:
                return None
            source_purl = source_purls[0]
            return PackageURL(
                type=source_purl.type,
                namespace=source_purl.namespace,
                name=source_purl.name,
                version=version,
            )

        return mock.patch(
            "purl2vcs.find_source_repo.find_package_version_tag_and_commit",
            side_effect=fake_tag_and_commit,
        )

    def _make_latest_package(self):
        return Package.objects.create(
            type="npm",
            name="lodash",
            version=self.latest_version,
            download_url=self.tarball_url,
            package_content=PackageContentType.SOURCE_ARCHIVE,
            vcs_url=self.vcs_url,
        )

    def test_health_rejects_non_npm_purl(self):
        response = self.client.get(
            self.endpoint,
            data={"purl": "pkg:pypi/django"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("purl", response.data)

    def test_health_rejects_versioned_purl(self):
        response = self.client.get(
            self.endpoint,
            data={"purl": "pkg:npm/lodash@4.17.21"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("purl", response.data)

    def test_health_rejects_invalid_purl(self):
        response = self.client.get(
            self.endpoint,
            data={"purl": "not-a-purl"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_health_collects_when_base_missing(self):
        Package.objects.all().delete()
        latest = self._make_latest_package()

        with (
            self._mock_latest_version(),
            self._sync_health_processing(),
            mock.patch(
                "packagedb.package_health.collect_latest_npm_package",
                return_value=(latest, None),
            ),
            self._mock_fetchcode_vcs_url(),
            self._mock_version_tag_and_commit(),
        ):
            response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data["purl"], self.purl)
        self.assertEqual(response.data["status"], "new")
        poll_response = self.client.get(
            self.endpoint,
            data={"purl": self.purl},
        )
        self.assertEqual(poll_response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(poll_response.data["status"], "new")
        base = Package.objects.get(
            type="npm",
            name="lodash",
            version="",
            package_content=PackageContentType.BASE_PACKAGE,
        )
        self.assertEqual(base.download_url, "https://registry.npmjs.org/lodash")
        versionless = Package.objects.get(
            package_content=PackageContentType.SOURCE_BASE_PACKAGE,
            version="",
        )
        self.assertEqual(response.data["source_purl"], versionless.package_url)
        self.assertEqual(versionless.vcs_url, self.vcs_url)
        self.assertNotIn("#", versionless.vcs_url)
        self.assertNotIn("/tree/", versionless.vcs_url)
        self.assertTrue(
            Package.objects.filter(
                package_content=PackageContentType.SOURCE_BASE_PACKAGE,
                version="",
                download_url=self.vcs_url,
            ).exists()
        )
        self.assertTrue(
            Package.objects.filter(
                package_content=PackageContentType.SOURCE_REPO,
                version=self.latest_version,
            ).exists()
        )
        self.assertEqual(
            Package.objects.filter(
                package_content__in=(
                    PackageContentType.SOURCE_BASE_PACKAGE,
                    PackageContentType.SOURCE_REPO,
                )
            ).count(),
            2,
        )
        self.assertTrue(ScannableURI.objects.filter(pipelines=["scan_repo_health"]).exists())
        self.assertEqual(PackageHealthMetrics.objects.count(), 0)

    def test_health_returns_cached_when_fresh_on_source(self):
        cached = PackageHealthMetrics.objects.create(
            package=self.npm_package,
            source_package=self.source_package,
            version=self.latest_version,
            metrics={"score": 0.9, "status": "cached"},
            score=0.9,
            date_collected=timezone.now(),
        )

        with self._mock_latest_version():
            response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["purl"], self.npm_package.package_url)
        self.assertEqual(response.data["source_purl"], self.source_package.package_url)
        self.assertEqual(response.data["metrics"], cached.metrics)
        self.assertEqual(response.data["score"], 0.9)
        self.assertEqual(PackageHealthMetrics.objects.count(), 1)

    def test_health_adopts_metrics_when_another_npm_shares_source(self):
        """
        Several npm packages can share one SOURCE_BASE_PACKAGE. After a scan for
        one npm package, a different npm PURL with the same source should get
        metrics (HTTP 200), not an already-indexed ScannableURI status.
        """
        from minecode.models import ScannableURI

        sibling_npm = Package.objects.create(
            type="npm",
            name="lodash.debounce",
            version="",
            download_url="https://registry.npmjs.org/lodash.debounce",
            package_content=PackageContentType.BASE_PACKAGE,
        )
        package_set = self.source_package.package_sets.first()
        package_set.add_to_package_set(sibling_npm)

        PackageHealthMetrics.objects.create(
            package=self.npm_package,
            source_package=self.source_package,
            version=self.latest_version,
            vcs_url=self.vcs_url,
            scoring_model="health",
            metrics={"score": 0.9, "status": "shared"},
            score=0.9,
            date_collected=timezone.now(),
        )
        ScannableURI.objects.create(
            uri=self.source_package.download_url,
            package=self.source_package,
            pipelines=["scan_repo_health"],
            scan_status=ScannableURI.SCAN_INDEXED,
            priority=100,
        )

        with mock.patch(
            "packagedb.package_health.get_latest_npm_version",
            return_value="4.0.8",
        ):
            response = self.client.get(
                self.endpoint,
                data={"purl": "pkg:npm/lodash.debounce"},
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["purl"], sibling_npm.package_url)
        self.assertEqual(response.data["source_purl"], self.source_package.package_url)
        self.assertEqual(response.data["metrics"], {"score": 0.9, "status": "shared"})
        self.assertEqual(response.data["score"], 0.9)
        self.assertEqual(PackageHealthMetrics.objects.count(), 2)
        self.assertTrue(
            PackageHealthMetrics.objects.filter(
                package=sibling_npm,
                source_package=self.source_package,
            ).exists()
        )

    def test_health_queues_when_stale(self):
        stale = PackageHealthMetrics.objects.create(
            package=self.npm_package,
            source_package=self.source_package,
            version=self.latest_version,
            metrics={"score": 0.1, "status": "stale"},
            score=0.1,
            date_collected=timezone.now(),
        )
        PackageHealthMetrics.objects.filter(pk=stale.pk).update(
            date_collected=timezone.now() - timedelta(days=8)
        )

        with (
            self._mock_latest_version(),
            self._sync_health_processing(),
        ):
            response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data["purl"], self.npm_package.package_url)
        self.assertEqual(response.data["source_purl"], self.source_package.package_url)
        self.assertEqual(response.data["status"], "new")
        poll_response = self.client.get(
            self.endpoint,
            data={"purl": self.purl},
        )
        self.assertEqual(poll_response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(poll_response.data["status"], "new")
        self.assertEqual(PackageHealthMetrics.objects.count(), 1)
        scannable = ScannableURI.objects.get(pipelines=["scan_repo_health"])
        self.assertEqual(ScannableURI.SCAN_NEW, scannable.scan_status)

    def test_health_request_creates_new_scannable_when_metrics_stale(self):
        """After MAX_AGE, create a new ScannableURI instead of resetting indexed."""
        from minecode.models import ScannableURI

        stale = PackageHealthMetrics.objects.create(
            package=self.npm_package,
            source_package=self.source_package,
            version=self.latest_version,
            metrics={"score": 0.1, "status": "stale"},
            score=0.1,
            date_collected=timezone.now(),
        )
        PackageHealthMetrics.objects.filter(pk=stale.pk).update(
            date_collected=timezone.now() - timedelta(days=8)
        )
        old_uri = ScannableURI.objects.create(
            uri=self.source_package.download_url,
            package=self.source_package,
            pipelines=["scan_repo_health"],
            scan_status=ScannableURI.SCAN_INDEXED,
            priority=100,
        )

        with self._mock_latest_version():
            response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data["status"], "new")
        old_uri.refresh_from_db()
        self.assertEqual(ScannableURI.SCAN_INDEXED, old_uri.scan_status)
        new_uri = (
            ScannableURI.objects.filter(
                package=self.source_package,
                pipelines=["scan_repo_health"],
            )
            .order_by("-id")
            .first()
        )
        self.assertNotEqual(old_uri.pk, new_uri.pk)
        self.assertEqual(ScannableURI.SCAN_NEW, new_uri.scan_status)
        self.assertTrue(new_uri.reindex_uri)

    def test_health_request_creates_new_scannable_on_terminal_failure(self):
        """Terminal-failure URIs must not be reset (SCIO duplicate project name)."""
        from minecode.models import ScannableURI

        for terminal_status in (
            ScannableURI.SCAN_FAILED,
            ScannableURI.SCAN_TIMEOUT,
            ScannableURI.SCAN_INDEX_FAILED,
        ):
            with self.subTest(scan_status=terminal_status):
                ScannableURI.objects.filter(package=self.source_package).delete()
                PackageHealthMetrics.objects.filter(package=self.npm_package).delete()
                failed = ScannableURI.objects.create(
                    uri=self.source_package.download_url,
                    package=self.source_package,
                    pipelines=["scan_repo_health"],
                    scan_status=terminal_status,
                    priority=100,
                    scan_error="previous failure",
                )

                with self._mock_latest_version():
                    response = self.client.get(
                        self.endpoint,
                        data={"purl": self.purl},
                    )

                self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
                self.assertEqual(response.data["status"], "new")
                failed.refresh_from_db()
                self.assertEqual(terminal_status, failed.scan_status)
                new_uri = (
                    ScannableURI.objects.filter(
                        package=self.source_package,
                        pipelines=["scan_repo_health"],
                    )
                    .order_by("-id")
                    .first()
                )
                self.assertNotEqual(failed.pk, new_uri.pk)
                self.assertEqual(ScannableURI.SCAN_NEW, new_uri.scan_status)
                self.assertTrue(new_uri.reindex_uri)

    def test_health_queues_when_metrics_missing(self):
        with self._mock_latest_version(), self._sync_health_processing():
            response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data["purl"], self.npm_package.package_url)
        self.assertEqual(response.data["source_purl"], self.source_package.package_url)
        self.assertEqual(response.data["status"], "new")
        poll_response = self.client.get(
            self.endpoint,
            data={"purl": self.purl},
        )
        self.assertEqual(poll_response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(poll_response.data["status"], "new")

    def test_health_error_when_no_source(self):
        Package.objects.all().delete()
        latest = Package.objects.create(
            type="npm",
            name="lodash",
            version=self.latest_version,
            download_url=self.tarball_url,
            package_content=PackageContentType.SOURCE_ARCHIVE,
            vcs_url="",
        )

        with (
            self._mock_latest_version(),
            self._sync_health_processing(),
            mock.patch(
                "packagedb.package_health.collect_latest_npm_package",
                return_value=(latest, None),
            ),
            mock.patch(
                "purl2vcs.find_source_repo.get_vcs_url_from_fetchcode",
                return_value=None,
            ),
        ):
            response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("No source package found", response.data["error"])
        self.assertEqual(PackageHealthMetrics.objects.count(), 0)

    def test_health_error_when_latest_version_unresolvable(self):
        """Registry 404 / fetchcode failure must be HTTP 400, not 500."""
        Package.objects.all().delete()

        with mock.patch(
            "packagedb.package_health.get_latest_npm_version",
            return_value=None,
        ):
            response = self.client.get(
                self.endpoint,
                data={"purl": "pkg:npm/does-not-exist-xyzzy"},
            )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Could not resolve latest version", response.data["error"])
        self.assertEqual(PackageHealthMetrics.objects.count(), 0)

    def test_health_polls_same_endpoint(self):
        with self._mock_latest_version(), self._sync_health_processing():
            create_response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )
            poll_response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )

        self.assertEqual(create_response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(create_response.data["status"], "new")
        self.assertEqual(poll_response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(poll_response.data["status"], "new")
        self.assertEqual(poll_response.data["purl"], self.npm_package.package_url)
        self.assertEqual(poll_response.data["source_purl"], self.source_package.package_url)

    def test_health_creates_base_when_only_versioned_exist(self):
        Package.objects.all().delete()
        latest = Package.objects.create(
            type="npm",
            name="lodash",
            version=self.latest_version,
            download_url=self.tarball_url,
            package_content=PackageContentType.SOURCE_ARCHIVE,
            vcs_url=self.vcs_url,
        )

        with (
            self._mock_latest_version(),
            self._sync_health_processing(),
            mock.patch(
                "packagedb.package_health.collect_latest_npm_package",
                return_value=(latest, None),
            ),
            self._mock_fetchcode_vcs_url(),
            self._mock_version_tag_and_commit(),
        ):
            response = self.client.get(
                self.endpoint,
                data={"purl": self.purl},
            )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data["status"], "new")
        self.assertTrue(
            Package.objects.filter(
                type="npm",
                name="lodash",
                download_url="https://registry.npmjs.org/lodash",
                package_content=PackageContentType.BASE_PACKAGE,
            ).exists()
        )

    def test_health_scoped_package(self):
        Package.objects.all().delete()
        latest = Package.objects.create(
            type="npm",
            namespace="@angular",
            name="core",
            version="18.2.0",
            download_url="https://registry.npmjs.org/@angular/core/-/core-18.2.0.tgz",
            package_content=PackageContentType.SOURCE_ARCHIVE,
            vcs_url="https://github.com/angular/angular.git",
        )

        with (
            mock.patch(
                "packagedb.package_health.get_latest_npm_version",
                return_value="18.2.0",
            ),
            self._sync_health_processing(),
            mock.patch(
                "packagedb.package_health.collect_latest_npm_package",
                return_value=(latest, None),
            ),
            mock.patch(
                "purl2vcs.find_source_repo.get_vcs_url_from_fetchcode",
                return_value="https://github.com/angular/angular.git",
            ),
            self._mock_version_tag_and_commit(),
        ):
            response = self.client.get(
                self.endpoint,
                data={"purl": "pkg:npm/%40angular/core"},
            )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data["status"], "new")
        self.assertTrue(
            Package.objects.filter(
                type="npm",
                namespace="@angular",
                name="core",
                package_content=PackageContentType.BASE_PACKAGE,
            ).exists()
        )
        self.assertTrue(
            Package.objects.filter(
                package_content=PackageContentType.SOURCE_BASE_PACKAGE,
                download_url="https://github.com/angular/angular.git",
                version="",
            ).exists()
        )
        self.assertTrue(
            Package.objects.filter(
                package_content=PackageContentType.SOURCE_REPO,
                version="18.2.0",
            ).exists()
        )
