**Bias_correction_spatial_downscaling**

This source code implements four bias correction methods: 

Quantile Delta Mapping (QDM), 
Quantile Mapping (QM), 
Detrended Quantile Mapping (DQM),
Empirical Quantile Mapping (EQM), 

combined with spatial interpolation and regridding techniques.
# Environment Setup

This project uses Python 3.10 and Conda to manage its computational environment.

## 1. Prerequisites

Before installing the project, make sure you have installed:

- Python (managed through Conda)
- Anaconda or Miniconda
- Git

**Recommended:** Ubuntu 22.04/24.04 or Windows with WSL2.

## 2. Create the Conda environment

Create the environment using the provided configuration file:

```bash
conda env create -f environment.yml
```
## 3. Activate the environment

```bash
conda activate py310
```
## 4. Install additional dependencies (if necessary)

If additional Python packages are listed in `requirements.txt` but are not included in the Conda environment:

```bash
pip install -r requirements.txt
```
## 5. Running
downscaling.py: Contains detailed configurations and parameters for the spatial downscaling process.

main.py: Provides the main workflow and instructions for running the source code.

To execute the downscaling process, refer to the instructions and configurations provided in main.py.
