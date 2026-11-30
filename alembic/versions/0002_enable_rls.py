"""enable RLS on all tables (Supabase Data API exposes public schema)

Revision ID: 0002
Revises: 0001
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TABLES = ["categories", "speakers", "contents", "content_categories", "content_speakers"]


def upgrade() -> None:
    # Sans policy, anon/authenticated n'ont aucun acces. Le backend se connecte avec le role
    # postgres du pooler, qui contourne RLS. Ignore hors PostgreSQL (tests SQLite).
    if op.get_bind().dialect.name != "postgresql":
        return
    for t in TABLES:
        op.execute(f'ALTER TABLE public."{t}" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for t in TABLES:
        op.execute(f'ALTER TABLE public."{t}" DISABLE ROW LEVEL SECURITY')
