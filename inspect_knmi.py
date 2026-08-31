import os
from dotenv import load_dotenv
from ingestion.knmi_api_client import KNMIApiClient

load_dotenv()
client = KNMIApiClient()

files = client.list_files(
    "etmaalgegevensKNMIstations", "1",
    params={"maxKeys": 10, "orderBy": "filename", "sorting": "desc"},
)

print(f"Got {len(files)} file(s):")
for f in files:
    print(" -", f.get("filename"), "| size:", f.get("size"), "| lastModified:", f.get("lastModified"))