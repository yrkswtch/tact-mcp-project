# Astrum MCP Server

アストルム.live（astrum-live.jp・国理社オンライン）を操作する。公式APIではなく画面の通信を使うため、サイト改修で動かなくなることがある。

## Files

| File | Description |
|------|-------------|
| `astrum.py` | 本体（ログイン・取得・登録） |
| `server.py` | MCPサーバー |
| `cli.py` | コマンド版。MCPがつながらないときも同じことができる。使い方は `python cli.py -h` |
| `print_online.py` | 当日プリントの組み立て・印刷（`cli.py print` から使う。Windows + SumatraPDF） |

## Setup

```bash
pip install -r requirements.txt
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `ASTRUM_LOGIN_ID` / `ASTRUM_PASSWORD` | 教室のログインID・パスワード |
| `ASTRUM_ENV_FILE` | 上の2つを書いたファイル（既定 `~/.tact-mcp/astrum.env`） |
| `ASTRUM_DATA_DIR` | ログイン状態・名簿・印刷記録・教材（既定 `~/.tact-mcp/astrum_data`）。**リポジトリに置かない** |

## 守ること

- 登録・コース追加/削除は plan（確認番号）→ commit の2段階。commit で保存＝課金。責任者のOKなしに commit しない
- ログインは使い回す。失敗したら次からは送信せずに止まる（回数制限・ロック防止）
- 授業ページの `allStudents` には他教室の生徒が入る。読まない・出力しない
