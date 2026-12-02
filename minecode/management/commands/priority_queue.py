#
# Copyright (c) nexB Inc. and others. All rights reserved.
# purldb is a trademark of nexB Inc.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/aboutcode-org/purldb for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

import logging
import sys

from minecode.management.commands import VerboseCommand
from minecode.models import PriorityResourceURI

logger = logging.getLogger(__name__)
logging.basicConfig(stream=sys.stdout)
logger.setLevel(logging.INFO)


class Command(VerboseCommand):
    help = (
        "Enqueue the PriorityResourceURI requests that were never processed. "
        "New requests are enqueued when they are created; use this command for "
        "requests created before that, for instance after an upgrade."
    )

    def handle(self, *args, **options):
        enqueued_count = 0
        for priority_resource_uri in PriorityResourceURI.objects.never_processed().iterator():
            priority_resource_uri.enqueue()
            enqueued_count += 1

        logger.info(f"Enqueued {enqueued_count} PriorityResourceURI request(s).")
