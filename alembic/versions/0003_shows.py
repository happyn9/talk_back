"""shows (emissions) and contents.show_id

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "shows",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("translations", sa.JSON(), nullable=False),
        sa.Column("poster_url", sa.String(500)),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_shows_slug", "shows", ["slug"], unique=True)
    op.create_index("ix_shows_is_active", "shows", ["is_active"])
    # batch : compatible PostgreSQL (prod) et SQLite (tests)
    with op.batch_alter_table("contents") as b:
        b.add_column(sa.Column("show_id", sa.Integer()))
        b.create_foreign_key("fk_contents_show_id", "shows", ["show_id"], ["id"], ondelete="SET NULL")
        b.create_index("ix_contents_show_id", ["show_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE public."shows" ENABLE ROW LEVEL SECURITY')  # comme les autres tables (Data API)


def downgrade() -> None:
    with op.batch_alter_table("contents") as b:
        b.drop_index("ix_contents_show_id")
        b.drop_constraint("fk_contents_show_id", type_="foreignkey")
        b.drop_column("show_id")
    op.drop_index("ix_shows_is_active", "shows")
    op.drop_index("ix_shows_slug", "shows")
    op.drop_table("shows")
