"""建立初版业务表，接入此前尚未加版本号的数据库。"""

from alembic import op
import sqlalchemy as sa

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ingredients",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("name", sa.String(40), nullable=False, unique=True),
        sa.Column("zone", sa.String(10), nullable=False),
        sa.Column("default_unit", sa.String(16), nullable=False),
        sa.Column("price", sa.Numeric(12, 3), nullable=True),
        if_not_exists=True,
    )
    op.create_table(
        "recipes",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("name", sa.String(60), nullable=False, unique=True),
        sa.Column("category", sa.String(10), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("steps", sa.Text(), nullable=False),
        if_not_exists=True,
    )
    op.create_table(
        "recipe_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("recipe_id", sa.String(40), sa.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ingredient_id", sa.String(40), sa.ForeignKey("ingredients.id"), nullable=False),
        sa.Column("amount", sa.Numeric(12, 3), nullable=True),
        sa.Column("unit", sa.String(16), nullable=True),
        sa.Column("hint", sa.String(8), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.UniqueConstraint("recipe_id", "ingredient_id", name="uq_recipe_ingredient"),
        if_not_exists=True,
    )
    op.create_table(
        "members",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("name", sa.String(40), nullable=False, unique=True),
        if_not_exists=True,
    )
    op.create_table(
        "member_avoids",
        sa.Column("member_id", sa.String(40), sa.ForeignKey("members.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("ingredient_id", sa.String(40), sa.ForeignKey("ingredients.id"), primary_key=True),
        if_not_exists=True,
    )
    op.create_table(
        "menus",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("days", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        if_not_exists=True,
    )
    op.create_table(
        "meals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("menu_id", sa.String(40), sa.ForeignKey("menus.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("slot", sa.String(8), nullable=False),
        sa.Column("recipe_id", sa.String(40), sa.ForeignKey("recipes.id"), nullable=True),
        sa.Column("locked", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("menu_id", "date", "slot", name="uq_menu_date_slot"),
        if_not_exists=True,
    )
    op.create_table(
        "shopping_lists",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("menu_id", sa.String(40), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("state", sa.String(8), nullable=False),
        if_not_exists=True,
    )
    op.create_table(
        "shopping_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("list_id", sa.String(40), sa.ForeignKey("shopping_lists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ingredient_id", sa.String(40), nullable=False),
        sa.Column("name", sa.String(40), nullable=False),
        sa.Column("zone", sa.String(10), nullable=False),
        sa.Column("amount", sa.Numeric(12, 3), nullable=False),
        sa.Column("unit", sa.String(16), nullable=False),
        sa.Column("sources", sa.JSON(), nullable=False),
        if_not_exists=True,
    )
    op.create_table(
        "plans",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("name", sa.String(40), nullable=False, unique=True),
        sa.Column("saved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        if_not_exists=True,
    )
    op.create_table(
        "settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        if_not_exists=True,
    )


def downgrade() -> None:
    for table in (
        "settings", "plans", "shopping_items", "shopping_lists", "meals", "menus",
        "member_avoids", "members", "recipe_items", "recipes", "ingredients",
    ):
        op.drop_table(table)
