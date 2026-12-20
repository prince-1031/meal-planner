"""增加持久的登录会话表与过期时间索引。"""

from alembic import op
import sqlalchemy as sa

revision = "0003_login_sessions"
down_revision = "0002_recipe_media_and_sides"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "login_sessions",
        sa.Column("token_digest", sa.String(64), primary_key=True),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
        if_not_exists=True,
    )
    op.create_index("ix_login_sessions_expires_at", "login_sessions", ["expires_at"], if_not_exists=True)


def downgrade() -> None:
    op.drop_index("ix_login_sessions_expires_at", table_name="login_sessions")
    op.drop_table("login_sessions")
