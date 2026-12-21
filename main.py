import os
import xarray as xr
import glob
from pathlib import Path
from downscaling import downscaling

# this function just apply for file have format base_dir/CMIP folder main/model/scenario
def control_full(base_dir,obs_folder_name,CMIP6_folder_name,variable,unit,
                 method, out_dir,shp_dir, attribute_shp,region,
                 run_historical = True,combine = ''):

    obs_path = os.path.join(base_dir,obs_folder_name)
    cmip6_path = os.path.join(base_dir, CMIP6_folder_name)

    models = [f for f in os.listdir(cmip6_path) if os.path.isdir(os.path.join(cmip6_path, f))]
    obs_files = [f for f in os.listdir(obs_path) if f.endswith(".nc")]

    scenarios = ["historical","G6sulfur","ssp585"]

    for model in models:
        main_root = os.path.join(cmip6_path,model) 
    
        for scenario in scenarios:
            print("scenario",scenario)
            if scenario != "historical":
                path = os.path.join(main_root,scenario)

                files = glob.glob(os.path.join(path, f"*_{scenario}*.nc"))
                print(files)
               
                historical = [
                    f.replace(scenario,"historical") for f in files 
                ]
            
                for i in range(len(files)):
                    obs_files[0] = os.path.join(obs_path,obs_files[0])
                    downscaling( obs_files[0],historical[i],files[i],method,variable,unit,
                                out_dir, model, scenario,
                                shp_dir, attribute_shp, region,
                                combine = '')
            elif scenario == "historical" and run_historical:
  
                path = os.path.join(main_root,scenario)
                files = glob.glob(os.path.join(path, f"*_{scenario}*.nc"))
                for i in range(len(files)):
                    obs_files[0] = os.path.join(obs_path,obs_files[0])
                    downscaling( obs_files[0],files[i],files[i],method,variable,unit,
                                out_dir, model, scenario,
                                shp_dir, attribute_shp, region,
                                combine = '')