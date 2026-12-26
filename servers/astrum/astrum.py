# -*- coding: utf-8 -*-
"""アストルム.live（国理社オンライン）を requests で操作する本体。

ID・パスワードは環境変数 ASTRUM_LOGIN_ID / ASTRUM_PASSWORD、無ければ ASTRUM_ENV_FILE（既定 ~/.tact-mcp/astrum.env）から読む。値は表示しない。
ログイン状態・印刷記録など教室固有のものは ASTRUM_DATA_DIR（既定 ~/.tact-mcp/astrum_data）に置き、リポジトリには置かない。

【重要】ログインの繰り返しは回数制限・アカウントロックのもと。ログイン状態を使い回し、失敗したら次からは送信せずに止まる。"""
import datetime, html, json, os, re, secrets, unicodedata, urllib.parse
import requests

BASE = "https://www.astrum-live.jp"
HOME = os.path.join(os.path.expanduser("~"), ".tact-mcp")
ENV = os.environ.get("ASTRUM_ENV_FILE") or os.path.join(HOME, "astrum.env")
DATA = os.environ.get("ASTRUM_DATA_DIR") or os.path.join(HOME, "astrum_data")
STOP = os.path.join(DATA, "login_stopped.json")
SESSION = os.path.join(DATA, "session.json")
PLANS = os.path.join(DATA, "plans")


class AstrumError(RuntimeError):
    pass


def _env():
    keys = ("ASTRUM_LOGIN_ID", "ASTRUM_PASSWORD")
    d = {k: os.environ.get(k, "") for k in keys}
    if not all(d.values()) and os.path.exists(ENV):
        for line in open(ENV, encoding="utf-8-sig"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                d[k.strip()] = v.strip()
    if not d.get("ASTRUM_LOGIN_ID") or not d.get("ASTRUM_PASSWORD"):
        raise AstrumError("ASTRUM_LOGIN_ID / ASTRUM_PASSWORD が空: " + ENV)
    return d


class Astrum:
    def __init__(self):
        os.makedirs(DATA, exist_ok=True)
        self.s = requests.Session()
        self.s.headers["User-Agent"] = "Mozilla/5.0"
        self.version = None
        # ログインは1分に数回で制限されるため、ログイン状態（cookie）を保存して使い回す
        if os.path.exists(SESSION):
            try:
                for k, v in json.load(open(SESSION, encoding="utf-8")).items():
                    self.s.cookies.set(k, v, domain="www.astrum-live.jp", path="/")
            except ValueError:
                pass
        if self._auth_page():
            self._login()
        self._keep()

    def _page(self, r):
        m = re.search(r'data-page="([^"]*)"', r.text)
        if not m:
            raise AstrumError(f"画面の形が想定と違う: {r.status_code} {r.url}")
        p = json.loads(html.unescape(m.group(1)))
        self.version = p.get("version")
        return p

    def _headers(self):
        return {"X-Inertia": "true", "X-Inertia-Version": self.version or "",
                "X-Requested-With": "XMLHttpRequest", "Accept": "text/html, application/xhtml+xml",
                "X-XSRF-TOKEN": urllib.parse.unquote(self.s.cookies.get("XSRF-TOKEN", ""))}

    def _auth_page(self):
        return self._page(self.s.get(BASE + "/teacher/student/create", timeout=30))["component"].startswith("Auth/")

    def _keep(self):
        with open(SESSION, "w", encoding="utf-8") as f:
            json.dump({c.name: c.value for c in self.s.cookies}, f)

    def _login(self):
        # 失敗したら次からは試さずに止まる（連続失敗はアカウントロックのもと）
        if os.path.exists(STOP):
            t, why = json.load(open(STOP, encoding="utf-8"))
            now = datetime.datetime.now().timestamp()
            if why == "limit" and now - t < 300:
                raise AstrumError("回数制限のあと5分間はログインしない。ブラウザで行うか、待つ")
            if why == "auth" and (not os.path.exists(ENV) or os.path.getmtime(ENV) <= t):
                raise AstrumError("前回ログインに失敗したため、試さずに止めた。" + ENV + " を直す（環境変数で渡している場合は " + STOP + " を消す）と再開する")
            os.remove(STOP)
        e = _env()
        self.s.cookies.clear()
        self._page(self.s.get(BASE + "/login", timeout=30))
        r = self.s.post(BASE + "/login", timeout=30, headers=self._headers(), allow_redirects=False,
                        json={"email": e["ASTRUM_LOGIN_ID"], "password": e["ASTRUM_PASSWORD"], "remember": ""})
        if r.status_code == 429:
            self._stop("limit")
            raise AstrumError("ログインの回数制限。1分ほど待ってからやり直す")
        if self._auth_page():
            self._stop("auth")
            raise AstrumError("ログインできない。やり直さない。" + ENV + " を確認")

    @staticmethod
    def _stop(why):
        with open(STOP, "w", encoding="utf-8") as f:
            json.dump([datetime.datetime.now().timestamp(), why], f)

    def get(self, path):
        r = self.s.get(BASE + path, timeout=30)
        r.raise_for_status()
        return self._page(r)

    # ---- 見る ----
    def students(self):
        p = self.get("/teacher/student")["props"]
        cn = {c["id"]: norm(c["name"]) for c in p["courses"]}
        out = []
        for s in p["students"]:
            ids = [int(x) for x in (s["course_ids"] or "").split(",") if x]
            out.append({"id": s["id"], "login_id": s["email"], "name": norm(s["name"]), "kana": s["name_kana"],
                        "grade": grade_name(s["grade_id"]), "courses": [{"id": i, "name": cn.get(i, "?")} for i in ids]})
        return out

    def courses(self, word=""):
        """いま登録できるコース。word は空白区切りで全部を含むもの。"""
        cs = self.get("/teacher/student/create")["props"]["courses"]
        ws = [norm(w) for w in word.split()]
        return [{"id": c["id"], "name": norm(c["name"]), "raw": c["name"], "grade": grade_name(c["grade_id"])}
                for c in cs if all(w in norm(c["name"]) for w in ws)]

    def student(self, sid):
        p = self.get(f"/teacher/student/{int(sid)}/edit")["props"]
        s = p["student"]
        return {"id": s["id"], "login_id": s["email"], "name": s["name"], "kana": s["name_kana"], "grade_id": s["grade_id"],
                "company_id": s["company_id"], "juku_id": s["juku_id"],
                "courses": [{"id": c["id"], "name": c["name"], "start": c["course_start_at"][:10]} for c in p["selected_courses"]]}

    def lessons(self, day, word="講習", materials_dir=None):
        """day の授業のうち自教室の生徒が居るもの。print_online.py の入力と同じ形。
        materials_dir を渡すと配布スライドをそこへ保存する。他教室の生徒（allStudents）は読まない。"""
        out = []
        for l in self.get("/teacher/lesson")["props"]["lessons"]:
            if not l["start_at"].startswith(day) or word not in l["course_name"]:
                continue
            p = self.get(f"/teacher/lesson/{l['lesson_id']}")["props"]
            q = p["lesson"]
            if not p["students"]:
                continue
            mk = [k for k in range(1, 7) if q.get(f"material_url_{k}") and q.get(f"is_approved_{k}")]
            x = {"id": q["lesson_id"], "course": q["course_name"], "no": q["lesson_name"], "start": q["start_at"],
                 "students": [s["name"] for s in p["students"]],
                 "tests": [q[f"url_check_test_{k}"] for k in range(1, 5) if q.get(f"url_check_test_{k}") and q.get(f"is_approved_test_{k}")],
                 "materials": [q[f"material_url_{k}"] for k in mk]}
            out.append(x)
            if materials_dir:
                for k in mk:
                    try:
                        self._material(q["lesson_id"], k, q[f"material_url_{k}"], materials_dir)
                    except (AstrumError, requests.RequestException) as e:  # 1件の失敗で他の授業を止めない
                        x.setdefault("errors", []).append(str(e))
        return out

    def _material(self, lid, k, url, d):
        f = os.path.join(d, os.path.basename(urllib.parse.unquote(url.split("?")[0])))
        if os.path.exists(f) and open(f, "rb").read(5) == b"%PDF-":
            return f
        r = self.s.get(f"{BASE}/lesson/{lid}/material/{k}", timeout=90)
        if r.status_code != 200 or r.content[:5] != b"%PDF-":
            raise AstrumError(f"配布スライドを取得できない: 授業{lid} 資料{k} ({r.status_code})")
        with open(f + ".tmp", "wb") as w:
            w.write(r.content)
        os.replace(f + ".tmp", f)
        return f

    # ---- 登録（2段階：plan_* で内容を出し、commit で保存） ----
    def _pick(self, words, grade_id):
        cs = self.courses()
        got = []
        for w in words:
            hit = [c for c in cs if (str(c["id"]) == str(w).strip() or all(x in c["name"] for x in norm(w).split()))]
            if len(hit) != 1:
                raise AstrumError(f"コース「{w}」が1つに決まらない: " + (" / ".join(f"{c['id']} {c['name']}" for c in hit) or "該当なし"))
            if hit[0]["grade"] != grade_name(grade_id):
                raise AstrumError(f"学年が合わない: {hit[0]['name']} は {hit[0]['grade']}、生徒は {grade_name(grade_id)}")
            got.append(hit[0])
        if len({c["id"] for c in got}) != len(got):
            raise AstrumError("同じコースが2回指定されている")
        return got

    def plan_add_student(self, code, name, kana, birth, grade, courses, start="today"):
        code, birth = str(code).strip(), re.sub(r"\D", "", str(birth))
        if not re.fullmatch(r"\d{6}", code):
            raise AstrumError("SKSの生徒コードは6桁")
        datetime.datetime.strptime(birth, "%Y%m%d")
        g = grade_id(grade)
        lid = _env()["ASTRUM_LOGIN_ID"][-4:] + "0000" + code
        for s in self.students():
            if s["login_id"] == lid or flat(s["name"]) == flat(name):
                raise AstrumError(f"すでに登録されている: {s['name']} {s['login_id']}（コースを足すなら add-course）")
        cs = self._pick(courses, g)
        if not cs:
            raise AstrumError("コースが1つ以上必要")
        return self._save_plan({"kind": "add_student", "login_id": lid, "name": name, "kana": kana, "birth": birth,
                                "grade_id": g, "add": cs, "start": _start(start)},
                               [f"新しい生徒: {name}（{kana}）{grade_name(g)}", f"ログインID: {lid} ※保存後は変更できない",
                                "パスワード: 生年月日8桁"] + [f"コース追加: {c['name']}" for c in cs] + [_start_text(start), PAY])

    def _find(self, who):
        hit = [s for s in self.students() if str(s["id"]) == str(who) or s["login_id"] == str(who) or flat(s["name"]) == flat(str(who))]
        if len(hit) != 1:
            raise AstrumError(f"生徒「{who}」が1人に決まらない（{len(hit)}人）")
        return self.student(hit[0]["id"])

    def plan_add_course(self, who, courses, start="today"):
        s = self._find(who)
        cs = self._pick(courses, s["grade_id"])
        dup = [c["name"] for c in cs if c["id"] in [x["id"] for x in s["courses"]]]
        if dup or not cs:
            raise AstrumError("すでに入っている: " + " / ".join(dup) if dup else "コースの指定がない")
        return self._save_plan({"kind": "edit", "before": s, "add": cs, "remove": [], "start": _start(start)},
                               [f"生徒: {norm(s['name'])} {grade_name(s['grade_id'])}"] + [f"今のコース: {norm(c['name'])}" for c in s["courses"]]
                               + [f"コース追加: {c['name']}" for c in cs] + [_start_text(start), PAY])

    def plan_remove_course(self, who, courses):
        s = self._find(who)
        rm = []
        for w in courses:
            hit = [c for c in s["courses"] if str(c["id"]) == str(w).strip() or all(x in norm(c["name"]) for x in norm(w).split())]
            if len(hit) != 1:
                raise AstrumError(f"外すコース「{w}」が1つに決まらない（{len(hit)}件）")
            rm.append(hit[0])
        if not rm:
            raise AstrumError("コースの指定がない")
        ids = [c["id"] for c in rm]
        return self._save_plan({"kind": "edit", "before": s, "add": [], "remove": ids, "start": 0},
                               [f"生徒: {norm(s['name'])} {grade_name(s['grade_id'])}"] + [f"コース削除: {norm(c['name'])}（{c['start']}〜）" for c in rm]
                               + [f"残るコース: {norm(c['name'])}" for c in s["courses"] if c["id"] not in ids])

    def _save_plan(self, plan, lines):
        plan["made"] = datetime.datetime.now().isoformat(timespec="seconds")
        token = secrets.token_hex(3)
        os.makedirs(PLANS, exist_ok=True)
        json.dump(plan, open(os.path.join(PLANS, token + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
        return {"token": token, "summary": lines, "note": "まだ保存していない。責任者のOKのあと commit で保存する（当日中だけ有効）"}

    def commit(self, token):
        if not re.fullmatch(r"[0-9a-f]{6}", token):
            raise AstrumError("確認番号の形が違う")
        f = os.path.join(PLANS, token + ".json")
        if not os.path.exists(f):
            raise AstrumError("確認番号が無い、または保存済み: " + token)
        p = json.load(open(f, encoding="utf-8"))
        if p["made"][:10] != datetime.date.today().isoformat():
            raise AstrumError("確認が昨日以前のもの。内容を出し直す")
        new = [{"id": c["id"], "name": c["raw"], "course_start_at": p["start"]} for c in p["add"]]
        if p["kind"] == "add_student":
            if any(s["login_id"] == p["login_id"] for s in self.students()):
                raise AstrumError("すでに登録されている: " + p["login_id"])
            u = self.get("/teacher/student/create")["props"]["auth"]["user"]
            body = {"company_id": u["company_id"], "juku_id": u["juku_id"], "email": p["login_id"], "password": p["birth"],
                    "name": p["name"], "name_kana": p["kana"], "course_changed": True, "course_ids": new, "grade_id": str(p["grade_id"])}
            method, path, want = "POST", "/teacher/student", {c["id"] for c in p["add"]}
        else:
            b = p["before"]
            if self.student(b["id"]) != b:
                raise AstrumError("確認のあとに内容が変わっている。出し直す")
            keep = [{"id": c["id"], "name": c["name"], "course_start_at": c["start"]} for c in b["courses"] if c["id"] not in p["remove"]]
            body = {"company_id": b["company_id"], "juku_id": b["juku_id"], "grade_id": b["grade_id"], "name": b["name"],
                    "name_kana": b["kana"], "course_changed": True, "course_ids": keep + new, "newPassword": "", "password_changed": False}
            method, path, want = "PATCH", f"/teacher/student/{b['id']}", {c["id"] for c in keep + new}
        os.remove(f)  # 二重保存を防ぐ。失敗したら plan からやり直す
        r = self.s.request(method, BASE + path, json=body, headers=self._headers(), timeout=60, allow_redirects=False)
        if r.status_code not in (302, 303):
            raise AstrumError(f"保存の返事が想定と違う({r.status_code})。students で実際の状態を確かめること")
        err = self.get(urllib.parse.urlsplit(r.headers["Location"]).path)["props"].get("errors")
        if err:
            raise AstrumError("保存できない: " + json.dumps(err, ensure_ascii=False))
        s = next((x for x in self.students() if x["login_id"] == (p.get("login_id") or p["before"]["login_id"])), None)
        if not s or {c["id"] for c in s["courses"]} != want:
            raise AstrumError("保存後の読み直しが合わない。画面で確かめること")
        return {"saved": True, "student": s, "detail": self.student(s["id"])["courses"]}


PAY = "※保存すると受講開始月から受講料が発生する"


def norm(t):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", t or "")).strip()


def flat(t):
    return norm(t).replace(" ", "")


def grade_name(g):
    g = int(g)
    return f"小{g-6}" if 7 <= g <= 12 else f"中{g-12}" if 13 <= g <= 15 else str(g)


def grade_id(n):
    m = re.fullmatch(r"(小[1-6]|中[1-3])", norm(n))
    if not m:
        raise AstrumError("学年は 小1〜中3")
    return int(n[-1:].translate(str.maketrans("１２３４５６", "123456"))) + (6 if norm(n)[0] == "小" else 12)


def _start(v):
    if v not in ("today", "next"):
        raise AstrumError("開始は today（本日から）か next（来月から）")
    return 0 if v == "today" else 1


def _start_text(v):
    return "開始: " + ("本日から" if v == "today" else "来月から")
