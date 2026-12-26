---
description: アストルム.live（国理社オンライン）の生徒・コースの確認と登録、当日の授業・教材の取得と印刷を行う
---

# アストルム 運用

「アストルム」「国理社オンラインの登録」「オンライン授業のプリント」等と言われたら実行する。

MCPツールを使う。つながらないときは `python -X utf8 servers/astrum/cli.py …` で同じことができる。

| したいこと | MCP | cli.py |
|---|---|---|
| 生徒と受講コースの一覧 | `astrum_students` | `students` |
| 登録できるコース | `astrum_courses(word)` | `courses 冬期 中3` |
| その日の授業・教材 | `astrum_lessons(day)` | `lessons 2026-12-28` |
| 生徒を追加（内容だけ） | `astrum_plan_add_student` | `add-student 生徒コード 氏名 カナ 生年月日 学年 コース…` |
| コースを追加（内容だけ） | `astrum_plan_add_course` | `add-course 生徒 コース…` |
| コースを外す（内容だけ） | `astrum_plan_remove_course` | `remove-course 生徒 コース…` |
| 保存する | `astrum_commit(token)` | `commit 確認番号` |
| 今日のプリントを印刷 | なし | `print`（`--dry` はPDFを作るだけ） |

## 登録の手順
1. 先に `students` で、すでに登録されていないかを見る
2. plan（add / remove）で内容と確認番号を出す
3. **summary を責任者に見せ、OKをもらう**。受講料が発生し、ログインIDは後から変えられない
4. `commit`。結果は保存後に読み直したもの。確認番号は当日だけ有効

## してはいけないこと
- OKなしの commit
- ログイン失敗後のやり直し（回数制限・ロックのもと。ツールは自動で止まる）
- 設定ファイルの中身の表示、`allStudents`（他教室の生徒）の読み出し

画面の通信の仕様は `docs/astrum-endpoints.md`。
