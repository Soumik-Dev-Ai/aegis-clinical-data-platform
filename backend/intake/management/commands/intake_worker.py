from time import sleep

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from subprocess import SubprocessError
from django.db import close_old_connections

from intake.worker import run_one, sweep
from .intake_check import image_ready


class Command(BaseCommand):
    help = "Process the C1 queue and expire abandoned transfers."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        if not settings.LOCAL:
            call_command("intake_check", role="worker")
        else:
            try:
                if not image_ready(settings.AEGIS_INSPECTION_IMAGE):
                    raise CommandError("A supported inspection image is required.")
            except (OSError, SubprocessError) as exc:
                raise CommandError("Inspection image probe unavailable.") from exc
        while True:
            close_old_connections()
            sweep()
            worked = run_one()
            if options["once"]:
                return
            if not worked:
                sleep(2)
