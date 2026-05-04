# sqlctx

Offline, in-memory MCP server that lets agents query a database **schema** (tables,
columns, foreign-key relationships) without ever touching the database. Point it
at a folder of DDL `.sql` files and it parses them with `simple-ddl-parser`,
normalizes the result, and exposes read-only tools over the Model Context
Protocol (FastMCP, stdio transport).

## Overview

```mermaid
graph LR
    subgraph Your Schema
        SQL[DDL Files]
    end

    subgraph sqlctx
        SRV[Schema Server]
    end

    subgraph AI Agents
        A1[Claude]
        A2[Copilot]
        A3[Custom Agents]
    end

    SQL --> SRV
    SRV --> A1
    SRV --> A2
    SRV --> A3
```

**No database connection required. Zero credentials. Fully offline.**

### Use Cases

| Scenario | How sqlctx Helps |
|----------|------------------|
| **SQL Query Generation** | Agent asks for table/column info, writes accurate queries |
| **Data Model Documentation** | Generate ERD or docs from schema automatically |
| **Code Review** | Validate SQL in PRs against actual schema |
| **Migration Planning** | Agent explores relationships to plan safe migrations |
| **Onboarding** | New devs ask agent about tables instead of digging through docs |

## Architecture

```mermaid
graph TB
    subgraph Input
        CFG[config.yml]
        DDL[.sql files]
    end

    subgraph Processing
        CFGL[config_loader.py]
        DL[ddl_loader.py]
        PR[parser.py]
        NM[normalizer.py]
        SS[SchemaStore]
    end

    subgraph Server
        MCP[mcp_server.py]
        T1[list_tables]
        T2[get_columns]
        T3[get_relationships]
        T4[reload_schema]
    end

    subgraph Clients
        CL1[Claude Desktop]
        CL2[Claude Code]
        CL3[MCP Inspector]
        CL4[Other Agents]
    end

    CFG --> CFGL
    DDL --> DL
    CFGL --> DL
    DL --> PR
    PR --> NM
    NM --> SS
    SS --> MCP

    MCP --- T1
    MCP --- T2
    MCP --- T3
    MCP --- T4

    MCP --> CL1
    MCP --> CL2
    MCP --> CL3
    MCP --> CL4
    CL1 --> MCP
    CL2 --> MCP
    CL3 --> MCP
    CL4 --> MCP
```

### Data Flow Summary

| Step | Component | Input | Output |
|------|-----------|-------|--------|
| 1 | `config_loader` | `config.yml` | validated config dict |
| 2 | `ddl_loader` | `ddl_path` directory | `[(relative_path, sql_text), ...]` |
| 3 | `parser` | SQL text + dialect | raw table dicts from `simple-ddl-parser` |
| 4 | `normalizer` | raw table dicts | `{tables: {...}, relationships: [...]}` |
| 5 | `SchemaStore` | normalized schema | queryable in-memory index |
| 6 | `mcp_server` | SchemaStore | MCP tools exposed via FastMCP |

## Install

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configure

Edit `config/config.yml`:

```yaml
dialect: oracle        # oracle | postgres | mysql | mssql | snowflake | bigquery | ...
ddl_path: ./ddl        # folder containing .sql files (recursive)
output_path: ./schema.json   # optional: dump normalized schema on startup
log_level: INFO
```

## Run

```powershell
# Start the MCP server (stdio transport)
python main.py

# Just build & export normalized schema, no server
python main.py --no-serve --export schema.json
```

## MCP tools

| Tool | Args | Returns |
|------|------|---------|
| `list_tables` | – | `string[]` |
| `get_columns` | `table: str` | `{table, columns}` |
| `get_relationships` | `table: str` | `{table, outgoing, incoming}` |
| `reload_schema` | – | `{status, table_count}` |

## Wire up a client

Inspector:

```powershell
npx -y @modelcontextprotocol/inspector python C:\dev\sqlctx\main.py
```

Claude Code:

```powershell
claude mcp add sqlctx --transport stdio -- python C:\dev\sqlctx\main.py
```

## Tests

```powershell
pytest -q
```

## Sample DDL

`ddl/` ships with three Oracle 19c files (`customers`, `products`,
`transactions`) including two foreign keys, identity columns, and check
constraints.
