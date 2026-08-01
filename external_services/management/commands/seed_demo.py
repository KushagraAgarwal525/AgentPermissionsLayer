from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from external_services.models import Agent


class Command(BaseCommand):
    help = "Seed demo agent and optional staff user for resolve endpoint."

    def add_arguments(self, parser):
        parser.add_argument("--agent-name", default="research-bot")
        parser.add_argument("--staff-username", default="admin")
        parser.add_argument("--staff-password", default="admin")
        parser.add_argument("--create-staff", action="store_true")

    def handle(self, *args, **options):
        agent, created = Agent.objects.get_or_create(
            name=options["agent_name"],
            defaults={"is_active": True},
        )
        verb = "Created" if created else "Found"
        self.stdout.write(self.style.SUCCESS(f"{verb} agent {agent.name} id={agent.id}"))

        if options["create_staff"]:
            User = get_user_model()
            user, user_created = User.objects.get_or_create(
                username=options["staff_username"],
                defaults={
                    "is_staff": True,
                    "is_superuser": True,
                    "email": "admin@example.com",
                },
            )
            if user_created:
                user.set_password(options["staff_password"])
                user.save()
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created staff user '{user.username}' / password '{options['staff_password']}'"
                    )
                )
            else:
                user.is_staff = True
                user.is_superuser = True
                user.save(update_fields=["is_staff", "is_superuser"])
                self.stdout.write(self.style.WARNING(f"Staff user '{user.username}' already exists."))
