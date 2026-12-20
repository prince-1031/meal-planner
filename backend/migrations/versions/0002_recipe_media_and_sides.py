"""增加菜谱封面地址和餐次配菜。"""

from alembic import op
import sqlalchemy as sa

revision = "0002_recipe_media_and_sides"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 上一版应用可能已经补过封面列。检查列后再原地添加，兼容旧 SQLite。
    if op.get_context().as_sql or not any(
        column["name"] == "image_url" for column in sa.inspect(op.get_bind()).get_columns("recipes")
    ):
        op.add_column("recipes", sa.Column("image_url", sa.String(300), nullable=True))

    op.create_table(
        "meal_sides",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meal_id", sa.Integer(), sa.ForeignKey("meals.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipe_id", sa.String(40), sa.ForeignKey("recipes.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.UniqueConstraint("meal_id", "recipe_id", name="uq_meal_side"),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table("meal_sides")
    op.drop_column("recipes", "image_url")
