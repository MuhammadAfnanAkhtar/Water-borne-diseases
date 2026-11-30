import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import psycopg2
from config.settings.base import env, BASE_DIR
import environ
environ.Env.read_env(BASE_DIR / '.env')
conn = psycopg2.connect(
    dbname='postgres',
    user=env('DB_USER', default='postgres'),
    password=env('DB_PASSWORD', default=''),
    host=env('DB_HOST', default='127.0.0.1'),
    port=env('DB_PORT', default='5432')
)
conn.autocommit = True
cur = conn.cursor()
cur.execute("SELECT pid, datname, usename, state, query FROM pg_stat_activity WHERE datname = 'template1'")
print('template1 sessions:', cur.fetchall())
cur.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'template1' AND pid != pg_backend_pid()")
print('terminated:', cur.fetchall())
conn.close()
