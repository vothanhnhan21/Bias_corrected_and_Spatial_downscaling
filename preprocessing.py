import pandas as pd
import numpy as np
import geopandas as gpd
import rioxarray as rio
import xesmf as xe
def clip_to_boundary(data, shp_dir, attribute,region):
    # data: input raster or NetCDF dataset
    # shp_dir: path to the study area shapefile
    # attribute: attribute field used to identify the study area
    # region: name of the study area
    # The default CRS used in this function is EPSG:4326.

    shapefile = gpd.read_file(shp_dir).to_crs("EPSG:4326") 
    # Read the shapefile and reproject it to EPSG:4326.
    geoms = shapefile.loc[shapefile[attribute] == region, "geometry"].iloc[0] 
    # Extract the geometry corresponding to the selected study area.
    minx, miny, maxx, maxy = geoms.bounds
    # Get the bounding box of the selected geometry.
    data = data.rio.write_crs("EPSG:4326")

    # Check the latitude coordinate order.
    # Crop the raster using the bounding box before polygon masking.
    # With all_touched=True, all pixels touched by the polygon are included.
    if data.lat[0] > data.lat[-1]:
       
        print("lat down")
        cropped = data.sel(
            lon=slice(minx, maxx),
            lat=slice(maxy, miny)  
        )
    
        cropped = cropped.rio.set_spatial_dims(x_dim="lon", y_dim="lat", inplace=False)

    else:
    
        print("lat up")
        cropped = data.sel(
            lon=slice(minx, maxx),
            lat=slice(miny, maxy)
        )
        cropped = cropped.rio.set_spatial_dims(x_dim="lon", y_dim="lat", inplace=False)

    masked = cropped.rio.clip([geoms], shapefile.crs, drop=True,all_touched=True)

    return masked

def standardize(ds , obs, var, unit, regrid, shp_dir, attribute,region):
    # ds: NetCDF dataset
    # vars: list of variables
    # units: list of units follow the order of variables
    # shp_dir: path to the study area shapefile
    # attribute: attribute field used to identify the study area
    # region: name of the study area
    # The default CRS used in this function is EPSG:4326.

    if var == 'pr':
        units_original = ds[var].attrs.get('units', '').lower().strip()
        if units_original in ['kg m-2 s-1', 'kg/m2/s', 'kg m**-2 s**-1']:
            ds['pr'] = ds['pr'] * 86400
    else:
        unit_original = ds[var].attrs.get('units', '').lower().strip()
        if units_original in ['k', 'kelvin']:
            ds[var] = ds[var] - 273.15
            ds[var].attrs['units'] = 'degC'

    keep_keys = ["units"]
    # Keep only the units attribute
    ds.attrs = {k: v for k, v in ds.attrs.items() if k in keep_keys}
    # Clean global dataset attributes

    for var in ds.data_vars:
        ds[var].attrs = {k: v for k, v in ds[var].attrs.items() if k in ["units"]}
    # Clean attributes of each data variable

    
    ds= ds.convert_calendar(
            'noleap',       
            dim='time',     
            align_on="date",  
            missing=None,   
            use_cftime=True 
        )
    # Convert different calendar types across datasets to a consistent noleap calendar

    ds.attrs['units'] = unit
    # Assign units to the dataset

    ds = ds.drop_vars(["lon_bnds", "lat_bnds"], errors="ignore")
    # Remove unnecessary coordinate bounds variables

    ds = clip_to_boundary(ds,region)
    # sync boundary and datum 

    ds['time']  = ds.time.dt.floor('D')
    # Normalize timestamps to midnight (00:00:00)
    if regrid:
        regridder = xe.Regridder(ds, obs, method= regrid, reuse_weights=False)
        ds = regridder(ds)
    # Regrid variable to the reference grid

    if ds[var].dtype != 'float32':
        ds[var] = ds[var].astype('float32')
    # Convert variable data type to float32

    return ds
