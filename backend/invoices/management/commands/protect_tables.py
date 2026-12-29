"""python manage.py protect_tables

Supabase can show the tables of a database on the internet through its "Data API".
We switch that off in Supabase. This command is a second lock, in case somebody switches it on again.

"Row level security" without any rule means: nobody may see a row, except the owner of the table.
Django made the tables, so Django is the owner and works as before.
It runs after every migrate (see build.sh), so new tables are closed too.
"""
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Close all tables for everyone except the owner."

    def handle(self, *args, **options):
        tables = connection.introspection.table_names()
        with connection.cursor() as cursor:
            for table in tables:
                name = connection.ops.quote_name(table)
                cursor.execute(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
        self.stdout.write(f"{len(tables)} tables are closed for everyone except the owner.")
