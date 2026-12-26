# -*- coding: utf-8 -*-
"""国理社オンライン（アストルム・講習コース）の当日プリントを、生徒ごとに1部ずつ印刷する。cli.py print から呼ぶ。
lessons.json = [{"id":1,"course":"…冬期講習…","no":"第1回","start":"YYYY-MM-DD HH:MM:SS",
                 "students":["氏名"],"tests":["https://….pdf"],"materials":["/storage/pdf/….pdf"]}]
確認テストは自分で取得。配布スライド(materials)は astrum.py が files へ保存したもの、無ければ Downloads のものを使う。
並び＝授業の時刻順に 確認テスト→配布スライド。各資料は紙の表から始める。1枚目の左上に「◯◯ ◯◯さん」。A4両面。
印刷済みは printed.json（生徒×授業ID）に残し、同じものは二度と刷らない。--dry は PDF を作るだけ。
生徒名を含むデータはすべて DATA（リポジトリの外）に置く。
"""
import sys,json,os,re,time,shutil,subprocess,urllib.parse,datetime,unicodedata
import fitz
from astrum import DATA as B
FD=os.path.join(B,'files'); OD=os.path.join(B,'out')
DL=os.path.join(os.path.expanduser('~'),'Downloads'); LOG=os.path.join(B,'printed.json')
SUM=os.path.join(os.path.expanduser('~'),'AppData','Local','SumatraPDF','SumatraPDF.exe'); FONT=r'C:\Windows\Fonts\meiryob.ttc'
W,H=595.28,841.89
for d in (FD,OD): os.makedirs(d,exist_ok=True)

def ok(p):
    try:
        with fitz.open(p) as d: return len(d)>0
    except Exception: return False
def get_test(u):
    p=os.path.join(FD,os.path.basename(urllib.parse.unquote(u.split('?')[0])))
    if not ok(p):
        r=subprocess.run(['curl','-sSfL','--max-time','90','-o',p,urllib.parse.quote(u,safe=':/?&=%')],capture_output=True,text=True)
        if r.returncode: raise RuntimeError('確認テストを取得できない: '+r.stderr.strip())
    if not ok(p): raise RuntimeError('PDFとして開けない')
    return p
def get_mat(path):
    n=os.path.basename(urllib.parse.unquote(path.split('?')[0])); p=os.path.join(FD,n)
    s,e=os.path.splitext(n)
    c=[f for f in os.listdir(DL) if f==n or re.fullmatch(re.escape(s)+r' ?\(\d+\)'+re.escape(e),f)]
    for f in c:
        q=os.path.join(DL,f)
        if not ok(p) and ok(q): shutil.copy2(q,p)
    if not ok(p): raise RuntimeError('配布スライドが無い（files にも Downloads にも）: '+n)
    return p
def add(o,path):
    with fitz.open(path) as d:
        for i,pg in enumerate(d):
            g=o.new_page(width=W,height=H); r=pg.rect
            if r.width>r.height: g.show_pdf_page(g.rect,d,i,rotate=90)
            elif abs(r.width-612)<1 and abs(r.height-792)<1: g.show_pdf_page(fitz.Rect(0,H-W*792/612,W,H),d,i)
            else: g.show_pdf_page(g.rect,d,i)
    if len(o)%2: o.new_page(width=W,height=H)
def pages():
    c="(Get-CimInstance Win32_PerfFormattedData_Spooler_PrintQueue | ? Name -eq '_Total').TotalPagesPrinted"
    try: return int(subprocess.run(['powershell','-NoProfile','-Command',c],capture_output=True,text=True,timeout=60).stdout.strip())
    except Exception: return None

def add_extra(L):
    """extra_students.json の生徒を、コース名が course の語をすべて含む授業に足す（名簿に居れば足さない）。"""
    z=lambda t:re.sub(r'\s','',unicodedata.normalize('NFKC',t))
    p=os.path.join(B,'extra_students.json')
    if not os.path.exists(p): return
    for e in json.load(open(p,encoding='utf-8')):
        for x in L:
            if all(z(w) in z(x['course']) for w in e['course']) and z(e['name']) not in map(z,x['students']):
                x['students'].append(e['name']); print('追加の生徒:',e['name'],x['course'].replace('　',' '),x['no'])

def main(path,dry=False):
    L=sorted(json.load(open(path,encoding='utf-8')),key=lambda x:x['start'])
    add_extra(L)
    log=json.load(open(LOG,encoding='utf-8')) if os.path.exists(LOG) else {}
    bad=0; ready={}
    today=datetime.date.today().isoformat()
    for x in L:
        t=f"{x['course'].replace('　',' ')} {x['no']} {x['start'][11:16]}"
        if x['start'][:10]!=today and not dry: print('NG 今日の授業ではない:',x['start'],t); bad+=1; continue
        if not x['tests'] and not x['materials']: print('NG 教材がまだ出ていない:',t); bad+=1; continue
        try: ready[x['id']]=[get_test(u) for u in x['tests']]+[get_mat(m) for m in x['materials']]
        except Exception as e: print('NG',t,e); bad+=1; continue
        if not x['materials']: print('注意 配布スライドが無い（確認テストだけ）:',t)
        print('教材OK',t,'/'.join(x['students']))
    for s in sorted({s for x in L for s in x['students']}):
        todo=[x for x in L if s in x['students'] and x['id'] in ready and (dry or f"{s}|{x['id']}" not in log)]
        if not todo: print('印刷なし（印刷済み、または教材なし）:',s); continue
        o=fitz.open()
        for x in todo:
            for p in ready[x['id']]: add(o,p)
        g=o[0]; g.insert_font(fontname='mb',fontfile=FONT); g.insert_text((36,52),s.replace('　',' ')+'さん',fontname='mb',fontsize=22)
        o.subset_fonts()
        f=os.path.join(OD,datetime.datetime.now().strftime('%Y%m%d_%H%M%S_')+re.sub(r'\s','',s)+'.pdf'); n=len(o)
        o.save(f,garbage=3,deflate=True); o.close()
        if dry: print(f'DRY {s} {n}頁 {n//2}枚 {f}'); continue
        b=pages()
        try: rc=subprocess.run([SUM,'-print-to-default','-silent','-print-settings','paper=A4,fit,duplexlong',f],timeout=240).returncode
        except subprocess.TimeoutExpired: rc='timeout'
        a=b
        for _ in range(60):
            a=pages()
            if None in (a,b) or a-b>=n: break
            time.sleep(3)
        sent = None not in (a,b) and a-b>=n
        # 送った可能性があるものは二重印刷を避けるため記録する
        if rc==0 or sent:
            for x in todo: log[f"{s}|{x['id']}"]={'at':datetime.datetime.now().isoformat(timespec='seconds'),'file':f,'confirmed':sent}
            json.dump(log,open(LOG,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
        if not sent: bad+=1
        print(('印刷OK' if sent else f'NG 印刷の完了を確認できない(rc={rc}, 頁 {b}→{a})'),s,f'{n}頁 {n//2}枚',f)
    print('結果:', 'すべて完了' if not bad else f'未完了・要確認 {bad}件')
    return 1 if bad else 0
if __name__=='__main__': sys.exit('cli.py print から使う')
