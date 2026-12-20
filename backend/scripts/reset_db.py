"""把数据库重置为示例数据。

用法（在 backend 目录）：

    .python\python.exe -m scripts.reset_db
"""

from app.db import init_db, session_scope
from app.seed import reset_data


def main() -> None:
    init_db()
    with session_scope() as session:
        reset_data(session)
    print("已重置为示例数据：100 道菜、62 种食材、3 名成员")


if __name__ == "__main__":
    main()
