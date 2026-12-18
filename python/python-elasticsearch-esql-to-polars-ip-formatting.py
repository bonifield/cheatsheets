# querying Elasticsearch using ES|QL and specifying the Arrow response format
# returns IPs (and some others) as bytes, not str
#
# this demonstrates three methods to get string IPs from Elasticsearch using
# ES|QL and Arrow format, JSON, and CSV response formats


import io
import ipaddress
import os
import polars as pl
from dotenv import load_dotenv
from elasticsearch import Elasticsearch


load_dotenv()


elastic_url = os.environ["ELASTIC_URL"]
elastic_api_encoded = os.environ["ELASTIC_API_ENCODED"]


es = Elasticsearch(
	elastic_url,
	api_key = elastic_api_encoded,
	ca_certs = "certs/ca-chain.pem",
	client_cert = "certs/public.pem",
	client_key = "certs/private.pem"
)


# used by _clean_ip_column
def _get_ip_string(v):
	if v is None:
		return None
	try:
		return str(ipaddress.ip_address(v))
	except:
		return v


# map_elements runs all of the given field's values
# through the bytes-to-str conversion function
def _clean_ip_column(df: pl.DataFrame, field: str) -> pl.DataFrame:
	if "ip" in field:
		#print(f"{field=}")
		df = df.with_columns(
			pl.col(field)
			.map_elements(_get_ip_string, return_dtype=pl.Utf8)
			.alias(field)
		)
	return df


#query = raw_input = input("Enter your ES|QL query: ")
query = 'SET unmapped_fields = "nullify"; FROM logs-* | WHERE @timestamp >= NOW() - 90 days | WHERE CIDR_MATCH(destination.ip, "127.0.0.0/24", "127.0.1.0/24") | STATS hit_count = COUNT(*) BY destination.ip | KEEP hit_count, destination.ip | SORT hit_count DESC | LIMIT 10000'
query = query.strip().replace("\\", "\\\\")


print(" Arrow response format returns IPs as bytes ".center(75, "="))
resp = es.esql.query(query=query, format="arrow")
df = pl.from_arrow(resp.body)
print(df)
print("\n\t|\n\t| convert IP bytes column to str\n\tV\n")
df = _clean_ip_column(df, field="destination.ip")
print(df)


print()


print(" JSON column names as Polars schema ".center(75, "="))
resp = es.esql.query(query=query)
columns = [col["name"] for col in resp.body["columns"]]
df = pl.DataFrame(resp.body["values"], schema=columns, orient="row")
print(df)


print()


print(" CSV format and io.StringIO() ".center(75, "="))
resp = es.esql.query(query=query, format="csv")
print(resp.body)
df = pl.read_csv(io.StringIO(resp.body))
print(df)


# expected output
# uv run python-elasticsearch-esql-to-polars-ip-formatting.py
'''
================ Arrow response format returns IPs as bytes ===============
shape: (2, 2)
┌───────────┬─────────────────────┐
│ hit_count ┆ destination.ip      │
│ ---       ┆ ---                 │
│ i64       ┆ binary              │
╞═══════════╪═════════════════════╡
│ 104013    ┆ b"\x7f\x00\x00\x01" │
│ 30242     ┆ b"\x7f\x00\x005"    │
└───────────┴─────────────────────┘

        |
        | convert IP bytes column to str
        V

shape: (2, 2)
┌───────────┬────────────────┐
│ hit_count ┆ destination.ip │
│ ---       ┆ ---            │
│ i64       ┆ str            │
╞═══════════╪════════════════╡
│ 104013    ┆ 127.0.0.1      │
│ 30242     ┆ 127.0.0.53     │
└───────────┴────────────────┘

==================== JSON column names as Polars schema ===================
shape: (2, 2)
┌───────────┬────────────────┐
│ hit_count ┆ destination.ip │
│ ---       ┆ ---            │
│ i64       ┆ str            │
╞═══════════╪════════════════╡
│ 104013    ┆ 127.0.0.1      │
│ 30242     ┆ 127.0.0.53     │
└───────────┴────────────────┘

======================= CSV format and io.StringIO() ======================
hit_count,destination.ip
104013,127.0.0.1
30242,127.0.0.53

shape: (2, 2)
┌───────────┬────────────────┐
│ hit_count ┆ destination.ip │
│ ---       ┆ ---            │
│ i64       ┆ str            │
╞═══════════╪════════════════╡
│ 104013    ┆ 127.0.0.1      │
│ 30242     ┆ 127.0.0.53     │
└───────────┴────────────────┘
'''
