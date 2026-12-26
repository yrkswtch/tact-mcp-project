# -*- coding: utf-8 -*-
"""アストルムのコマンド版（MCPがつながらないときもこれで動く）。
python -X utf8 cli.py students | courses [語] | lessons [YYYY-MM-DD] [--out lessons.json] [--materials フォルダ]
  print [--dry] [--lessons lessons.json]   今日の講習の教材を取って生徒別に印刷（--lessons は手で用意した一覧を使う）
  add-student 生徒コード 氏名 カナ 生年月日 学年 コース... [--start today|next]
  add-course 生徒 コース... [--start today|next] | remove-course 生徒 コース... | commit 確認番号
add/remove は内容を出すだけ。commit で初めて保存（課金）。責任者のOKなしに commit しない。"""
import argparse, datetime, json, os, sys
from astrum import Astrum, DATA

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
q = p.add_subparsers(dest="c", required=True)
q.add_parser("students")
x = q.add_parser("courses"); x.add_argument("word", nargs="*")
x = q.add_parser("lessons"); x.add_argument("day", nargs="?", default=datetime.date.today().isoformat())
x.add_argument("--out"); x.add_argument("--materials")
x = q.add_parser("print"); x.add_argument("--dry", action="store_true"); x.add_argument("--lessons")
x.add_argument("--day", default=datetime.date.today().isoformat(), help="--dry のときだけ今日以外も可")
x = q.add_parser("add-student")
for a in ("code", "name", "kana", "birth", "grade"): x.add_argument(a)
x.add_argument("courses", nargs="+"); x.add_argument("--start", default="today")
x = q.add_parser("add-course"); x.add_argument("who"); x.add_argument("courses", nargs="+"); x.add_argument("--start", default="today")
x = q.add_parser("remove-course"); x.add_argument("who"); x.add_argument("courses", nargs="+")
x = q.add_parser("commit"); x.add_argument("token")
a = p.parse_args()


def do_print():
    f = a.lessons
    if not f:
        fd = os.path.join(DATA, "files")
        os.makedirs(fd, exist_ok=True)
        L = Astrum().lessons(a.day, materials_dir=fd)
        print(f"取得OK {a.day} 自教室の生徒がいる講習授業 {len(L)}件", flush=True)
        for m in [m for i in L for m in i.get("errors", [])]:
            print("NG", m)
        if not L:
            return 0
        f = os.path.join(DATA, f"lessons_{a.day.replace('-', '')}.json")
        json.dump(L, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import print_online
    return print_online.main(f, a.dry)


try:
    if a.c == "print":
        sys.exit(do_print())
    t = Astrum()
    r = {"students": lambda: t.students(), "courses": lambda: t.courses(" ".join(a.word)),
         "lessons": lambda: t.lessons(a.day, materials_dir=a.materials),
         "add-student": lambda: t.plan_add_student(a.code, a.name, a.kana, a.birth, a.grade, a.courses, a.start),
         "add-course": lambda: t.plan_add_course(a.who, a.courses, a.start),
         "remove-course": lambda: t.plan_remove_course(a.who, a.courses), "commit": lambda: t.commit(a.token)}[a.c]()
    if a.c == "lessons" and a.out:
        json.dump(r, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{a.day} 自教室の生徒がいる講習授業 {len(r)}件 → {a.out}")
    for i in r if isinstance(r, list) else [r]:
        print(json.dumps(i, ensure_ascii=False))
except Exception as e:
    print("NG", type(e).__name__, e); sys.exit(1)
