from src.normalizer import normalize
from src.schema_store import SchemaStore


def _sample_parsed():
    return [
        {
            "table_name": "customers",
            "schema": None,
            "primary_key": ["customer_id"],
            "columns": [
                {"name": "customer_id", "type": "NUMBER", "size": 10, "nullable": False, "references": None},
                {"name": "email", "type": "VARCHAR2", "size": 120, "nullable": False, "references": None},
            ],
        },
        {
            "table_name": "transactions",
            "schema": None,
            "primary_key": ["transaction_id"],
            "columns": [
                {"name": "transaction_id", "type": "NUMBER", "size": 12, "nullable": False, "references": None},
                {
                    "name": "customer_id",
                    "type": "NUMBER",
                    "size": 10,
                    "nullable": False,
                    "references": {"table": "customers", "column": "customer_id", "schema": None},
                },
            ],
        },
    ]


def test_normalize_shape():
    schema = normalize(_sample_parsed())
    assert "customers" in schema["tables"]
    cust = schema["tables"]["customers"]["columns"]
    assert cust["customer_id"]["pk"] is True
    assert cust["customer_id"]["nullable"] is False
    assert cust["customer_id"]["type"] == "NUMBER(10)"
    assert cust["email"]["pk"] is False


def test_normalize_relationships():
    schema = normalize(_sample_parsed())
    rels = schema["relationships"]
    assert len(rels) == 1
    r = rels[0]
    assert r["from_table"] == "transactions"
    assert r["from_column"] == "customer_id"
    assert r["to_table"] == "customers"
    assert r["to_column"] == "customer_id"


def test_schema_store_lookups():
    store = SchemaStore(normalize(_sample_parsed()))
    assert "customers" in store.list_tables()
    cols = store.get_columns("CUSTOMERS")
    assert "columns" in cols
    assert "customer_id" in cols["columns"]
    rels = store.get_relationships("customers")
    assert rels["incoming"] and rels["incoming"][0]["from_table"] == "transactions"
    assert store.get_columns("does_not_exist")["error"]
