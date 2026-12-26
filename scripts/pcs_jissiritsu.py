# -*- coding: utf-8 -*-
"""PCS実施率（IEB420）の取得と 100% 化。

指標＝ SKS の /service/IEB420.wpp の「実施率」小/中/高。
実施率 = 実施回数がN回以上の生徒 ÷ その区分の掲載生徒数（既定 N=1）。
問題を作成するだけで実施回数に載る（採点は不要）。

使い方:
    python pcs_jissiritsu.py            # 実施率を表示するだけ（read-only）
    python pcs_jissiritsu.py --plan     # 未実施者と適用モデルを一覧（作成しない）
    python pcs_jissiritsu.py --apply    # 未実施者に問題作成 → 100% 化
    python pcs_jissiritsu.py --apply --stale 60   # 直近60日以内に作成済みの人も対象外にせず作る場合は --stale 0

単元モデル（MATH / ENG / KOKUGO）は一例。教室の進度に合わせて直すこと。
"""
from __future__ import annotations
import argparse
import datetime
import io
import json
import math
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
os.environ.setdefault("SKS_ENV_FILE", os.path.join(os.path.expanduser("~"), ".tact-mcp", "sks.env"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "servers", "sks"))

import server  # noqa: E402
from bs4 import BeautifulSoup  # noqa: E402

# IEB420 の教科ラジオ: 1=数学 / 2=英語。PCSの kyoukakb とは別番号なので注意。
IEB420_KK = {"数": "1", "英": "2"}
PCS_KK = {"数": "2", "英": "3", "国": "4"}

# 学年別 単元モデル（2026-08 実績。過去テストPDFの逆引き＋pcs_layout_notes の「過去2年遡り」）
MATH = {
    "小4": "1201_33,1204_31,1301_31,1302_32,1303_31,1304_31,1305_32,1307_31,2301_31,3301_31,3302_31,3303_31,1401_31,1402_31,1403_31,1404_31,2401_31,2402_31,3401_31,3402_31",
    "小5": "1305_32,1307_31,3303_31,1401_31,1402_31,1404_31,1405_31,1408_31,1409_31,2401_31,2402_31,2403_31,3401_31,3402_31,3403_31,3404_31,1501_31,1502_31,1503_31,1504_31,2501_31,3501_31",
    "小6": "1409_32,1411_32,3404_31,1501_31,1502_31,1503_31,1504_31,1504_32,1505_33,1505_34,1507_31,1507_32,2501_31,2501_32,3501_31,3501_32,3502_31,3503_31,1601_31,1602_31,1602_32,1603_31,2601_31,3602_31",
    "中1": "1505_34,1507_31,1507_32,1602_31,1602_32,1603_31,1605_32,2601_31,3601_31,3604_31,1701_01,1701_02,1701_03,1701_04,1701_05,1701_08,1702_02,1702_04,1703_01,2701_01,3701_02",
    "中2": "1503_32,1505_34,1507_32,1602_32,1603_31,1604_31,1605_32,1609_31,1701_03,1701_04,1701_05,1701_08,1702_04,1702_09,1703_05,1704_02,1801_01,1801_03,2701_02,2701_04,3604_31,3701_03,3701_04,3702_01,3702_03",
    "中3": "1701_03,1701_04,1701_08,1702_04,1703_03,1704_02,1801_02,1802_01,1802_02,1803_02,1804_01,1901_01,1901_02,1902_02,1902_04,1903_04,2701_07,2801_01,2801_04,3701_02,3702_01,3702_03,3801_01,3802_01",
    "高1": "1901_01,1901_02,1902_01,1902_02,1902_03,1903_01,1903_04,2901_01,2901_02,2901_03,3901_02,3901_04,3902_01,3902_02,3902_03,3903_02",
    "高2": "1001_02,1002_01,1003_01,1004_01,1004_02,1004_03,1004_04,1005_01,1005_02,1005_03,1007_01,1008_01,4001_01,4001_02,4001_03,4002_01,4002_02,4002_03,4004_01,4004_02,4005_01,4005_02",
    "高3": "1001_02,1002_01,1004_02,1005_03,2001_01,2002_02,2003_02,2005_01,2006_01,3002_01,3002_02,3002_03,3002_05,3003_01,3003_02,3003_03,4001_02,4002_01,4004_01,5001_01,5001_02,5001_04,6001_01,6001_02,6002_01",
}
ENG = {
    "中1": "1701_03,1702_02,1703_01,1703_02,1708_02,1711_01,2701_01,2701_02,3701_01,3701_02,3701_03,3702_10,4711_01,6701_01,6702_01,6703_01,6707_01",
    "中2": "1703_01,1706_02,1707_03,1708_10,1711_01,1801_02,1802_01,1803_02,1804_01,1806_01,1806_11,1807_02,1808_10,1809_02,1810_01,2701_06,2701_09,2802_10,3701_02,3701_03,3702_06,3803_02,3810_02,4710_01,4711_01,6801_01",
    "中3": "1701_03,1702_02,1703_01,1706_02,1707_01,1708_10,1711_01,1801_02,1802_01,1803_02,1804_01,1806_02,1807_02,1808_10,1809_03,1810_01,1901_02,1902_01,1903_03,1905_04,2701_09,2802_10,3701_02,3701_03,3702_06,3801_02,3803_03,3810_02,3811_02,3902_01,4810_02,4811_01,6806_01",
    "高1": "1001_01,1002_01,1003_01,1004_01,1004_03,1005_02,1901_02,1902_01,1903_01,1903_04,1905_01,1905_04,1905_10,2901_02,3902_01,3902_03,3910_02,3911_02,4901_01,4901_10,4902_01,5901_01,5911_01,5911_03,5911_05,6901_01,6903_01,6905_01",
    "高2": "1002_01,1002_02,1003_01,1003_02,1004_01,1004_02,1004_03,2001_01,2002_01,2004_01,3001_01,3001_02,3002_01,3003_01,3003_02,3009_01,3010_01,3011_01",
    "高3": "1001_02,1002_02,1003_02,1004_02,1005_03,2001_02,2002_02,2003_04,2004_02,2005_02,2006_02,3001_03,3002_04,3003_02,3004_02,3005_02,3005_04,3006_02,3007_02,3008_02,3009_02,3010_02,3011_02,5001_01",
}
# 小学国語（kyoukakb=4 / kyouzaikb=1）。IEB420 には出ないので実施率には効かないが参考として保持。
KOKUGO = {
    "小3": "1302_31,2101_31,2102_31,2103_31,2201_31,2202_31,2203_31,2301_31,2302_31,3202_31,4202_31,5201_31",
    "小4": "1402_31,2201_31,2202_31,2203_31,2301_31,2302_31,2303_31,2401_31,2402_31,3302_31,4302_31,5301_31",
    "小5": "1502_31,2301_31,2302_31,2303_31,2401_31,2402_31,2403_31,2501_31,2502_31,3402_31,4402_31,5401_31",
    "小6": "1602_31,2401_31,2402_31,2403_31,2501_31,2502_31,2503_31,2601_31,2602_31,3502_31,4502_31,5501_31",
}
MODELS = {"数": MATH, "英": ENG, "国": KOKUGO}

# 学年セルは {コード}:{学年名}。高校は A/B/C（数字ではない）。
ROW_RE = re.compile(r"^[0-9A-C]:(小|中|高|成)")
GRADE_RE = re.compile(r"^[0-9A-C]:(.+)$")


def fetch_ieb420(subject: str):
    """IEB420 の一覧を取得。戻り値 (rows, asofdate)。rows=[(学年セル, 生徒CD, 氏名, 実施回数, 最新実施日)]"""
    s = server._get_session()
    s.get(f"{server.BASE_URL}/service/IEB420.wpp")  # セッション確立が必須
    r = s.get(f"{server.BASE_URL}/service/IEB420.wpp",
              params={"cmd": "ax", "param": f"0|{IEB420_KK[subject]}"})
    parts = r.text.split("|")  # レスポンスは HTML|JS
    m = re.search(r"asofdate'\)\.value = '([^']+)'", parts[1] if len(parts) > 1 else "")
    soup = BeautifulSoup(parts[0], "html.parser")
    rows = []
    for tr in soup.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) < 6:
            continue
        c = [x.get_text(" ", strip=True) for x in tds]
        if not ROW_RE.match(c[0] or ""):
            continue
        dates = re.findall(r"\d{4}/\d{2}/\d{2}", c[6] if len(c) > 6 else "")
        rows.append((c[0], c[1], c[2], int(c[3] or 0), dates[0] if dates else ""))
    return rows, (m.group(1) if m else "")


def rate(rows, num: int = 1):
    """IEB420 の calc2() を再現。区分別 (母数, 該当数, パーセント)。"""
    band = {"小": [0, 0], "中": [0, 0], "高": [0, 0]}
    for g, _cd, _nm, cnt, _d in rows:
        k = "小" if g[0] < "7" else ("中" if g[0] < "A" else "高")
        band[k][0] += 1
        if min(cnt, 29) >= num:
            band[k][1] += 1
    out = {}
    for k, (tot, hit) in band.items():
        out[k] = (tot, hit, math.floor(hit * 100.0 / tot + 0.5) if tot else None)
    return out


def show_rate(num: int = 1):
    for subject in ("数", "英"):
        rows, asof = fetch_ieb420(subject)
        print(f"■ {subject}  基準日={asof}  掲載={len(rows)}名  （実施{num}回以上）")
        for k, (tot, hit, pct) in rate(rows, num).items():
            print(f"   {k}: {'-' if pct is None else str(pct) + '%'}   ({hit}/{tot}名)")
        print()


def build_plan(stale_days: int):
    """実施率を下げている生徒＝実施回数0 を抽出。stale_days>0 ならその日数以内の作成済みも除外。"""
    today = datetime.date.today()
    plan = []
    for subject in ("数", "英"):
        rows, _asof = fetch_ieb420(subject)
        for g, cd, nm, cnt, last in rows:
            grade = GRADE_RE.match(g).group(1)
            if grade not in MODELS[subject]:
                continue  # モデル未整備の学年はスキップ（成人など）
            if cnt >= 1:
                if stale_days <= 0:
                    continue
                if last:
                    d = datetime.date(*map(int, last.split("/")))
                    if (today - d).days <= stale_days:
                        continue
                else:
                    continue
            plan.append({"subject": subject, "grade": grade, "cd": cd, "nm": nm,
                         "cnt": cnt, "last": last or "なし",
                         "units": MODELS[subject][grade]})
    return plan


def apply_plan(plan):
    ok = ng = 0
    for p in plan:
        try:
            res = json.loads(server.pcs_create_problem(p["cd"], p["units"], PCS_KK[p["subject"]], True))
            good = res.get("result") == "OK"
            ok, ng = ok + good, ng + (not good)
            print(f"[{res.get('result')}] {p['grade']} {p['nm']} {p['subject']} "
                  f"単元{res.get('selected_units')} kaisu={res.get('kaisu')}")
        except Exception as e:  # 1件失敗しても続行し、最後に件数を出す
            ng += 1
            print(f"[EXC] {p['grade']} {p['nm']} {p['subject']}: {e}")
    print(f"\n作成 OK={ok} NG={ng}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true", help="対象を一覧するだけ（作成しない）")
    ap.add_argument("--apply", action="store_true", help="対象に問題作成して実施率を100%にする")
    ap.add_argument("--num", type=int, default=1, help="実施率のしきい値N（既定1＝画面の既定値）")
    ap.add_argument("--stale", type=int, default=0,
                    help="この日数より古い作成済みも対象に含める（0=実施0回のみ）")
    a = ap.parse_args()

    if not (a.plan or a.apply):
        show_rate(a.num)
        return

    plan = build_plan(a.stale)
    print(f"対象 {len(plan)}件")
    for p in plan:
        print(f"   {p['grade']:<3}{p['cd']} {p['nm']:<12}{p['subject']} "
              f"実施{p['cnt']}回 前回={p['last']} 単元{len(p['units'].split(','))}")
    if not a.apply:
        return
    print()
    apply_plan(plan)
    print()
    show_rate(a.num)


if __name__ == "__main__":
    main()
