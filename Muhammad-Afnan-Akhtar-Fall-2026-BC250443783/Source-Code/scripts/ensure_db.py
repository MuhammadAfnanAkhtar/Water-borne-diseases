import os, sys, pathlib
# Ensure project root is on sys.path for config import
project_root = pathlib.Path(__file__).resolve().parents[2]
sys.path.append(str(project_root))

os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.development')
import django
django.setup()
from django.conf import settings
import psycopg

db_cfg = settings.DATABASES['default']
name = db_cfg['NAME']
user = db_cfg['USER']
password = db_cfg['PASSWORD']
host = db_cfg['HOST']
port = db_cfg['PORT']

# Connect to default postgres DB to ensure target DB exists
conn_str = f"host={host} port={port} user={user} password={password} dbname=postgres"
try:
    with psycopg.connect(conn_str) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute('SELECT 1 FROM pg_database WHERE datname = %s', (name,))
            exists = cur.fetchone()
            if not exists:
                print(f'Creating database {name}')
                cur.execute(f'CREATE DATABASE {name}')
            else:
                print(f'Database {name} already exists')
except Exception as e:
    print('Error connecting to PostgreSQL:', e)
