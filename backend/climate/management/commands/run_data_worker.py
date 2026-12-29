"""Single consumer for both queues with PostgreSQL-backed liveness."""
import logging
from time import sleep

from django.core.management.base import BaseCommand
from django.db import DatabaseError, close_old_connections, connections

from climate.jobs import claim, process, heartbeat
from rotation import jobs as rotation_jobs

log = logging.getLogger(__name__)


def cycle():
    close_old_connections()
    heartbeat()
    job = claim()
    if job:
        process(job)
    rotation = rotation_jobs.claim()
    if rotation:
        rotation_jobs.process(rotation)
    return bool(job or rotation)


class Command(BaseCommand):
    help = "Poll PostgreSQL for leased provider and rotation jobs."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        delay = 1
        while True:
            try:
                busy = cycle()
                delay = 1
            except DatabaseError as error:
                connections.close_all()
                if options["once"]:
                    raise
                log.warning("Database unavailable (%s), reconnecting in %ds", type(error).__name__, delay)
                sleep(delay)
                delay = min(30, delay * 2)
                continue
            except Exception:
                if options["once"]:
                    raise
                log.exception("Worker cycle failed. Unfinished jobs retain bounded leases.")
                sleep(5)
                continue
            if options["once"]:
                return
            if not busy:
                sleep(2)
