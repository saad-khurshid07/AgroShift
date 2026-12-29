from time import sleep

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from coreui.notifications import ready, send_due


class Command(BaseCommand):
    help = "Poll for due canal reminders independently of climate and rotation jobs."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        if not ready():
            raise CommandError("Set the web push public/private keys and contact email.")
        while True:
            close_old_connections()
            send_due()
            if options["once"]:
                return
            sleep(20)
