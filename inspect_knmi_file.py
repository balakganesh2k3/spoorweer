import os
from dotenv import load_dotenv
from ingestion.knmi_api_client import KNMIApiClient
import xarray as xr
import io

load_dotenv()
client = KNMIApiClient()

filename = "KIS___OPER_P___OBS_____L2.nc"
download_url = client.get_download_url("etmaalgegevensKNMIstations", "1", filename)
raw_bytes = client.download_file(download_url)

print(f"Downloaded {len(raw_bytes)} bytes")

with open("knmi_sample.nc", "wb") as f:
    f.write(raw_bytes)

ds = xr.open_dataset("knmi_sample.nc")
print("\nVariables:", list(ds.variables))
print("\nDimensions:", dict(ds.dims))

for coord_name in ("time", "Time", "date"):
    if coord_name in ds.coords:
        print(f"\n{coord_name} range: {ds[coord_name].values.min()} to {ds[coord_name].values.max()}")
        print(f"{coord_name} count: {ds[coord_name].size}")

print("\nStation coords:", [c for c in ds.coords if "station" in c.lower()])