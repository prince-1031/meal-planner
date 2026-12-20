"""领域异常与统一错误码。

所有可预期的业务失败都用这里的异常抛出，由 main.py 的异常处理器
渲染成统一结构：

    {"error": {"code": "...", "message": "...", "hint": "...", "context": {}}}

约定：
- message 说"发生了什么"，给人看；
- hint 说"下一步怎么办"，必须可执行；
- context 放相关 ID，便于前端定位和写测试断言。
"""

from __future__ import annotations

from typing import Any


class MealWeekError(Exception):
    """业务异常基类。"""

    code = "E_UNKNOWN"
    status_code = 422

    def __init__(
        self,
        message: str,
        hint: str = "",
        context: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint
        self.context = context or {}

    def to_payload(self) -> dict[str, Any]:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "hint": self.hint,
                "context": self.context,
            }
        }


class ValidationError(MealWeekError):
    """入参不合法。"""

    code = "E_VALIDATE"


class DuplicateError(MealWeekError):
    """重名。"""

    code = "E_DUPLICATE"
    status_code = 409


class NotFoundError(MealWeekError):
    """引用的对象不存在。"""

    code = "E_NOT_FOUND"
    status_code = 404


class ReferencedError(MealWeekError):
    """对象被引用，禁止删除。"""

    code = "E_REFERENCED"
    status_code = 409


class StateError(MealWeekError):
    """当前状态不允许该操作。"""

    code = "E_STATE"
    status_code = 409


class NoSolutionError(MealWeekError):
    """约束互斥，排不出菜单。"""

    code = "E_NO_SOLUTION"


class NotEnoughRecipesError(MealWeekError):
    """可用菜谱不足以填满一周。"""

    code = "E_RECIPES_NOT_ENOUGH"


class StorageError(MealWeekError):
    """持久化失败。"""

    code = "E_STORAGE"
    status_code = 500


class UnknownUnitError(MealWeekError):
    """单位不存在。"""

    code = "E_UNIT_UNKNOWN"


class UnitMismatchError(MealWeekError):
    """单位维度不同，不能相加。"""

    code = "E_UNIT_MISMATCH"
    status_code = 409


class HintNotComputableError(MealWeekError):
    """提示量不能参与计算。"""

    code = "E_HINT_NOT_COMPUTABLE"
