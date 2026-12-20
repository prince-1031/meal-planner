"""采购清单用例：生成、查询、导出。"""

from __future__ import annotations

import csv
import io
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.aggregator import build as aggregate
from app.domain.aggregator import round_amount
from app.domain.errors import NotFoundError, StateError
from app.domain.units import get_unit
from app.models import ShoppingItem, ShoppingList
from app.schemas_shopping import ShoppingItemOut, ShoppingListOut
from app.services import constraint_service, mapping, menu_service


def current(session: Session) -> ShoppingList | None:
    return session.scalar(
        select(ShoppingList).order_by(ShoppingList.generated_at.desc()).limit(1)
    )


def require_list(session: Session) -> ShoppingList:
    row = current(session)
    if row is None:
        raise NotFoundError(
            "还没有采购清单",
            hint="先确认菜单，再生成清单",
        )
    return row


def generate(session: Session) -> ShoppingList:
    menu = menu_service.require_menu(session)
    if menu.state == "draft":
        raise StateError(
            "菜单还没确认，不能生成清单",
            hint="先确认菜单，再生成采购清单",
        )

    context = constraint_service.build_context(session)
    people = context.settings.get("people")
    base_servings = context.settings.get("baseServings", 2) or 2
    servings = Decimal("1")
    if people:
        servings = Decimal(str(people)) / Decimal(str(base_servings))
    items = aggregate(
        mapping.domain_menu(menu),
        context.recipes,
        context.ingredients,
        servings=servings,
    )

    for old in session.scalars(select(ShoppingList)).all():
        session.delete(old)
    session.flush()

    row = ShoppingList(
        id=f"l_{uuid4().hex[:10]}",
        menu_id=menu.id,
        state="valid",
    )
    for item in items:
        row.items.append(
            ShoppingItem(
                ingredient_id=item.ingredient_id,
                name=item.name,
                zone=item.zone,
                amount=item.amount,
                unit=item.unit_id,
                sources=list(item.sources),
            )
        )

    session.add(row)
    menu.state = "listed"
    session.flush()
    return row


def to_out(row: ShoppingList) -> ShoppingListOut:
    return ShoppingListOut(
        id=row.id,
        menu_id=row.menu_id,
        state=row.state,
        items=[
            ShoppingItemOut(
                ingredient_id=item.ingredient_id,
                name=item.name,
                zone=item.zone,
                amount=round_amount(item.amount),
                unit=item.unit,
                sources=list(item.sources or []),
            )
            for item in row.items
        ],
    )


def _amount_text(amount: Decimal) -> str:
    return format(round_amount(amount), "f")


def _unit_symbol(unit_id: str) -> str:
    return get_unit(unit_id).symbol


def export(session: Session, fmt: str) -> tuple[str, str, str]:
    """返回 (内容, Content-Type, 文件名)。"""
    row = require_list(session)
    if row.state != "valid":
        raise StateError(
            "清单已过期，请重新生成",
            hint="菜单改动后清单会失效，重新生成即可",
        )

    if fmt == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["分区", "食材", "数量", "单位", "来源"])
        for item in row.items:
            writer.writerow(
                [
                    item.zone,
                    item.name,
                    _amount_text(item.amount),
                    _unit_symbol(item.unit),
                    "、".join(item.sources or []),
                ]
            )
        # Excel 需要 BOM 才能正确识别 UTF-8 中文
        return "\ufeff" + buffer.getvalue(), "text/csv; charset=utf-8", "mealweek-shopping.csv"

    lines = ["一周食单 · 采购清单", ""]
    zone = None
    for item in row.items:
        if item.zone != zone:
            zone = item.zone
            lines.append(f"【{zone}】")
        sources = "、".join(item.sources or [])
        lines.append(
            f"- {item.name} {_amount_text(item.amount)} {_unit_symbol(item.unit)}（{sources}）"
        )
    return "\n".join(lines), "text/plain; charset=utf-8", "mealweek-shopping.txt"
