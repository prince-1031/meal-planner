r"""打印数据库概览，用于验收与排查。

用法（在 backend 目录）：

    .python\python.exe -m scripts.inspect_db
"""

from sqlalchemy import func, select

from app.db import session_scope
from app.models import Ingredient, Member, Recipe, RecipeItem


def main() -> None:
    with session_scope() as session:
        recipes = session.scalar(select(func.count()).select_from(Recipe))
        ingredients = session.scalar(select(func.count()).select_from(Ingredient))
        items = session.scalar(select(func.count()).select_from(RecipeItem))
        members = session.scalar(select(func.count()).select_from(Member))
        hints = session.scalar(
            select(func.count())
            .select_from(RecipeItem)
            .where(RecipeItem.hint.is_not(None))
        )
        samples = session.scalars(select(Recipe).order_by(Recipe.name).limit(3)).all()

    print(f"菜谱 {recipes} / 食材 {ingredients} / 用料 {items} / 成员 {members} / 提示量 {hints}")
    for recipe in samples:
        print(f"  - {recipe.name}（{recipe.minutes} 分钟，{recipe.category}）")


if __name__ == "__main__":
    main()
