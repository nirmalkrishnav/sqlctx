from src.parser import parse_ddl, resolve_output_mode


def test_resolve_output_mode_aliases():
    assert resolve_output_mode("oracle") == "oracle"
    assert resolve_output_mode("PostgreSQL") == "postgres"
    assert resolve_output_mode("unknown-thing") == "sql"


def test_parse_oracle_ddl_basic():
    sql = """
    CREATE TABLE customers (
        customer_id NUMBER(10) PRIMARY KEY,
        email VARCHAR2(120) NOT NULL UNIQUE
    );
    """
    tables = parse_ddl([("inline.sql", sql)], "oracle")
    assert len(tables) == 1
    t = tables[0]
    assert t["table_name"] == "customers"
    col_names = [c["name"] for c in t["columns"]]
    assert "customer_id" in col_names
    assert "email" in col_names


def test_parse_skips_bad_file():
    good = "CREATE TABLE t1 (id NUMBER(10) PRIMARY KEY);"
    bad = "this is not sql at all !!!"
    tables = parse_ddl([("bad.sql", bad), ("good.sql", good)], "oracle")
    names = [t["table_name"] for t in tables]
    assert "t1" in names
