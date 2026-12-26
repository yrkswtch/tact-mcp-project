# アストルム.live (astrum-live.jp) エンドポイント一覧
<!-- 最終更新: 2026-12-27 画面のスクリプトと実通信で確認。★は送信内容の確認のみで、保存は未実施 -->

Laravel + Inertia (Vue)。各ページの HTML の `data-page="…"` 属性に JSON（component / props / version）が入る。

## 認証
- GET `/login` → POST `/login` JSON `{email: ログインID, password, remember: ""}`
- ヘッダ: `X-Inertia: true`, `X-Inertia-Version`, `X-Requested-With: XMLHttpRequest`, `X-XSRF-TOKEN`（cookie `XSRF-TOKEN` をURLデコード）
- 未ログインのとき component が `Auth/` で始まる
- **⚠ 短時間に続けてログインすると受け付けられなくなる（約1分で回復）。cookie を使い回す。リトライ禁止**

## 見る
- GET `/teacher/student` — props.students（`email` がログインID、`course_ids` はカンマ区切り）、props.courses（全コース）。パスワードも含まれるため出力しない
- GET `/teacher/student/create` — props.courses（いま登録できるコース）
- GET `/teacher/student/{id}/edit` — props.student, props.selected_courses
- GET `/teacher/lesson` — props.lessons
- GET `/teacher/lesson/{id}` — props.lesson, props.students。props.allStudents は他教室を含む（使わない）
  - 確認テスト `url_check_test_1..4`（`is_approved_test_k` が真のものだけ）、配布スライド `material_url_1..6`（`is_approved_k`）
- GET `/lesson/{id}/material/{k}` — 配布スライドのPDF

## 登録（課金が発生する）
- ★POST `/teacher/student` — `company_id, juku_id`（props.auth.user）, `email, password, name, name_kana, course_changed: true, course_ids: [{id, name, course_start_at}], grade_id: "15"`
- ★PATCH `/teacher/student/{id}` — `company_id, juku_id, grade_id, name, name_kana, course_changed: true, course_ids（全件。外すコースは入れない）, newPassword: "", password_changed: false`
- `course_start_at`: 新規は 0=本日から / 1=来月から、既存は `YYYY-MM-DD`
- DELETE `/teacher/student/{id}` — 生徒の削除。ツールには入れていない

## 値
- `grade_id`: 7–12=小1–小6、13–15=中1–中3
- ログインID: 教室コード4桁 + `0000` + SKS生徒コード6桁（保存後は変更不可）。初期パスワードは生年月日8桁
- コース名に「講習」= 期別、「A 年度」= 通年（別料金）
