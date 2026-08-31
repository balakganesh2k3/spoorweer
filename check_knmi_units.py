import xarray as xr

ds = xr.open_dataset("knmi_sample.nc")

for var in ["TG", "RH", "DDVEC", "FHVEC", "UG", "EV24", "PG"]:
    print(var, "→ units:", ds[var].attrs.get("units"), "| long_name:", ds[var].attrs.get("long_name"))