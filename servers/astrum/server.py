# -*- coding: utf-8 -*-
"""アストルム MCP サーバー。中身は astrum.py。登録は plan（確認番号）→ commit の2段階。"""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("astrum")


def _run(f):
    from astrum import Astrum
    try:
        return f(Astrum())
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


@mcp.tool()
def astrum_students() -> object:
    """自教室の生徒一覧と、入っているコース。"""
    return _run(lambda a: a.students())


@mcp.tool()
def astrum_courses(word: str = "") -> object:
    """登録できるコース。word は空白区切り（例「冬期 中3理科」）。名前に「講習」があれば期別、「A 年度」は通年で別料金。"""
    return _run(lambda a: a.courses(word))


@mcp.tool()
def astrum_lessons(day: str) -> object:
    """day(YYYY-MM-DD)の講習の授業と、受講する自教室の生徒・教材。"""
    return _run(lambda a: a.lessons(day))


@mcp.tool()
def astrum_plan_add_student(code: str, name: str, kana: str, birth: str, grade: str, courses: list[str], start: str = "today") -> object:
    """生徒の新規追加の内容を出す（保存しない）。code=SKS生徒コード6桁、birth=YYYYMMDD、grade=中3など、start=today/next。"""
    return _run(lambda a: a.plan_add_student(code, name, kana, birth, grade, courses, start))


@mcp.tool()
def astrum_plan_add_course(student: str, courses: list[str], start: str = "today") -> object:
    """既存の生徒にコースを足す内容を出す（保存しない）。"""
    return _run(lambda a: a.plan_add_course(student, courses, start))


@mcp.tool()
def astrum_plan_remove_course(student: str, courses: list[str]) -> object:
    """コースを外す内容を出す（保存しない）。"""
    return _run(lambda a: a.plan_remove_course(student, courses))


@mcp.tool()
def astrum_commit(token: str) -> object:
    """plan の確認番号の内容を保存する。課金が発生する。summary を責任者に見せ、OKをもらってから呼ぶ。"""
    return _run(lambda a: a.commit(token))


if __name__ == "__main__":
    mcp.run()
