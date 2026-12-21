from cmethods import adjust
import os
import xarray as xr
import glob
import numpy as np
from pathlib import Path
from xsdba.adjustment import DetrendedQuantileMapping, EmpiricalQuantileMapping
from preprocessing import standardize

# Main function for bias correction and downscaling of precipitation and temperature

# obs_dir: Path to the reference observational dataset
# simh_dir: Path to the historical simulation dataset
# simp_dir: Path to the future simulation dataset
# method: Bias correction method:
#         quantile_delta_mapping, quantile_mapping,
#         empirical_quantile_mapping, detrended_quantile_mapping
# unit: Target unit of the variable
# out_dir: Root directory for saving output files
# model: Name of the climate model
# scenario: Name of the climate scenario
# shp_dir: Path to the shapefile defining the study area
# attribute_shp: Shapefile attribute used to identify the study area
# region: Name of the study area
# combine: Whether to merge multiple outputs into a single file (default: "")

def downscaling(obs_dir, simh_dir, simp_dir, method, variable, unit, 
                out_dir, model,scenario, 
                shp_dir, attribute_shp, region,
                combine = ""):

    threshold = 1
    # threshold to separate wet/dry 
    training_period = ["1980-01-01", "2005-12-30"]
    #time of building quantile function
    out_dir_nc = f"{out_dir}/{method}/{model}/{scenario}"
    # output direction format

    if combine == "":
        file_nc = f"BCSD_{model}_{scenario}_{region}_{variable}.nc"
        os.makedirs(out_dir_nc,exist_ok=True)
        out_nc = os.path.join(out_dir_nc,file_nc)
    # File format for individual outputs (when combine is False) 

    
    obs = xr.open_dataset(obs_dir)
    obs_standardized = standardize(obs, obs, variable, unit, '', shp_dir, attribute_shp, region)

    simh = xr.open_dataset(simh_dir)
    simh_standardized = standardize(simh, obs, variable, unit, 'nearest_s2d', shp_dir, attribute_shp, region)
    # Standardize temporal coordinates, regrid spatial data, and clip to the shapefile boundary

    simh_train = simh_standardized.sel(time = slice(training_period[0],training_period[1]))
    common_time = np.intersect1d(obs_standardized.time.values, simh_train.time.values)
    obs_train = obs_standardized.sel(time=common_time)
    simh_train_seled = simh_train.sel(time=common_time)
    # Select matching dates from both datasets to construct quantile functions over the training period

    if scenario == "historical":
        simp_standardized = simh_standardized
    else:
        simp = xr.open_dataset(simp_dir)   
        simp_standardized = standardize(simh, obs, variable, unit, 'nearest_s2d', shp_dir, attribute_shp, region)  
        simp_standardized = simp_standardized.sel(time = slice("2015-01-01","2100-12-30"))

    if variable != "pr":

        qdm = adjust(
            method=method,
            obs=obs_train[variable],
            simh=simh_train_seled[variable],
            simp=simp_standardized[variable],
            n_quantiles=1000,
            kind="+", 
            
        )

        if method == "detrended_quantile_mapping":
            obs_train[variable].attrs["units"] = unit
            simh_train_seled[variable].attrs["units"] = unit
            simp_standardized[variable].attrs["units"] = unit
            
            adj_mul = DetrendedQuantileMapping.train(simh_train_seled[variable], 
                                                    simh_train_seled[variable],
                                        kind="+",
                                        nquantiles=1000,
                                        )
            
            qdm = adj_mul.adjust(simh[variable])
            qdm = qdm.rename(variable)
        if method == "empircal_quantile_mapping":
            obs_train[variable].attrs["units"] = unit
            simh_train_seled[variable].attrs["units"] = unit
            simp_standardized[variable].attrs["units"] = unit
            
            adj_mul = EmpiricalQuantileMapping.train(simh_train_seled[variable], 
                                                    simh_train_seled[variable],
                                        kind="+",
                                        nquantiles=1000,
                                        )
            
            qdm = adj_mul.adjust(simh[variable])
            qdm = qdm.rename(variable)
   
            
    else:
        trace = 0.05
        
        simh_trace = simh_train_seled.copy()
        simp_trace = simp.copy()

        simh_trace[variable] = xr.where(simh_trace[variable] == 0, trace, simh_trace[variable])
        simp_trace[variable] = xr.where(simp_trace[variable] == 0, trace, simp_trace[variable])
        
        
        qdm = adjust(
            method=method,
            obs=obs_train[variable], 
            simh=simh_trace[variable],
            simp=simp_trace[variable],
            n_quantiles=1000,
            kind="*",
            max_scaling_factor = 5,
        )
        qdm[variable] = xr.where(qdm[variable] < threshold, 0, qdm[variable])
        
        if method == "detrended_quantile_mapping":
                obs_train[variable].attrs["units"] = unit
                simh_trace[variable].attrs["units"] = unit
                simp_trace[variable].attrs["units"] = unit
                adj_mul = DetrendedQuantileMapping.train(obs_train[variable], 
                                                simh_trace[variable],
                                    kind="*",
                                    nquantiles=1000,
                                    
                                    )
                qdm = adj_mul.adjust(simp_trace[variable],interp='linear',
                                    extrapolation='constant',)
                qdm = qdm.rename(variable)
        
        if method == "empirical_quantile_mapping":
                obs_train[variable].attrs["units"] = unit
                simh_trace[variable].attrs["units"] = unit
                simp_trace[variable].attrs["units"] = unit
                adj_mul = EmpiricalQuantileMapping.train(obs_train[variable], 
                                                simh_trace[variable],
                                    kind="*",
                                    nquantiles=1000,
                                    
                                    )
                qdm = adj_mul.adjust(simp_trace[variable],interp='linear',
                                    extrapolation='constant',)
                qdm = qdm.rename(variable)
        qdm = xr.where(qdm < threshold, 0, qdm)
        
    print("adjust success")

    if combine != "":
        folder_main = Path(out_dir_nc)
        file_main = list(folder_main.glob(f"BCSD_{model}_{scenario}_{region}_{combine}_{variable}.nc"))
        with xr.open_dataset(file_main[0]) as data:
            data_copy = data.copy()
        data_copy = xr.merge([data_copy,qdm], compat="override")
        file_temp = f"{model}_{scenario}_{region}_{variable}.nc"
        out_temp = os.path.join(out_dir_nc,file_temp)
        
        data_copy.to_netcdf(out_temp,mode="w")
        os.replace(out_temp, file_main[0])
        del folder_main, file_main,data_copy, file_temp, out_temp,qdm
        
    else:
        qdm.to_netcdf(out_nc)
    