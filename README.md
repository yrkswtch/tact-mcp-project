# tact-mcp-project

MCP (Model Context Protocol) servers for automating cram school classroom operations.

Built for Claude Code. Handles student management, inquiry tracking, website content updates, and PCS test system.

## Prerequisites

- [Claude Code](https://claude.ai/code) or any MCP-compatible AI agent
- Python 3.12+
- Network access to TACT VPN (required for SKS/WebSupport)
- Python packages:
  ```bash
  pip install mcp requests beautifulsoup4 pycryptodome
  ```

## Install (Claude Code Plugin)

```
/plugin install tact-mcp@yrkswtch/tact-mcp-project
```

You'll be prompted to enter your classroom credentials on install. Passwords are stored securely in the system keychain.

### Local Testing

```bash
git clone https://github.com/yrkswtch/tact-mcp-project.git
claude --plugin-dir ./tact-mcp-project
```

## Project Structure

```
tact-mcp-project/
├── .claude-plugin/        # Plugin manifest
├── .mcp.json              # MCP server definitions
├── skills/                # Claude Code skills (auto-registered)
│   ├── sks-login/         # SKS auto-login
│   ├── sks-student-info/  # Student info viewer
│   ├── sks-inquiry/       # Inquiry registration
│   ├── sks-video/         # Video system SSO
│   ├── sks-pcs/           # PCS test operations
│   ├── websupport-ops/    # WebSupport operations
│   ├── astrum-ops/        # Astrum online lessons
│   └── classroom-hp-update/ # Classroom website CMS
├── servers/               # MCP server implementations
│   ├── sks/               # WEB-SKS student management
│   ├── websupport/        # WEB SUPPORT inquiry management
│   ├── astrum/            # Astrum online lessons (students, courses, handouts)
│   └── classroom-web-update/ # Schoolie-net CMS
├── docs/                  # Endpoint specs & GUI automation notes
└── scripts/               # Utility scripts
```

## Manual Setup (without plugin)

For MCP-compatible agents other than Claude Code, register each server manually:

```bash
# SKS
claude mcp add sks \
  -e SKS_BASE_URL=http://sks.example.internal \
  -e SKS_SSK2_URL=http://sks-ssk2.example.internal \
  -e SKS_ACCOUNT=your_account \
  -e SKS_PASSWORD=your_password \
  -e SKS_CLASSROOM=your_code \
  -- python3 /path/to/servers/sks/server.py

# WebSupport
claude mcp add tact-websupport \
  -e WEBSUPPORT_ACCOUNT=your_account \
  -e WEBSUPPORT_PASSWORD=your_password \
  -- python3 /path/to/servers/websupport/server.py

# Schoolie-net
claude mcp add schoolie-net \
  -e SCHOOLIE_CLASSROOM_ID=your_classroom_id \
  -e SCHOOLIE_USERNAME=your_username \
  -e SCHOOLIE_PASSWORD=your_password \
  -- python3 /path/to/servers/classroom-web-update/server.py

# Astrum
claude mcp add astrum \
  -e ASTRUM_LOGIN_ID=your_login_id \
  -e ASTRUM_PASSWORD=your_password \
  -- python3 /path/to/servers/astrum/server.py
```

## Tech Stack

- Python 3.12+
- [FastMCP](https://github.com/jlowin/fastmcp) - MCP server framework
- requests + BeautifulSoup4 - Web scraping
- pycryptodome - AES encryption (SKS login)

## Documentation

| File | Description |
|------|-------------|
| [docs/sks-endpoints.md](docs/sks-endpoints.md) | SKS HTTP API specification |
| [docs/sks-gui-automation.md](docs/sks-gui-automation.md) | SKS browser automation notes |
| [docs/websupport-endpoints.md](docs/websupport-endpoints.md) | WebSupport API specification |
| [docs/websupport-gui-automation.md](docs/websupport-gui-automation.md) | WebSupport browser automation notes |
| [docs/astrum-endpoints.md](docs/astrum-endpoints.md) | Astrum page/endpoint specification |
| [docs/classroom-endpoints.md](docs/classroom-endpoints.md) | Schoolie-net CMS API specification |
| [docs/classroom-gui-automation.md](docs/classroom-gui-automation.md) | Schoolie-net browser automation notes |

