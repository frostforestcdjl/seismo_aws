# California Seismic Station Pair Availability

This repository provides a workflow for estimating and visualizing daily and annual seismic station-pair availability in California within specified interstation distances, using continuous waveform archives from the Northern California Earthquake Data Center (NCEDC) and Southern California Earthquake Data Center (SCEDC).

The workflow is designed to evaluate potential station-pair availability for large-scale ambient noise cross-correlation and statewide seismic velocity monitoring.

## Repository Structure

```text
.
├── run_station_pair_count.py
├── mseeds1_count.py
├── plot_station_pair_count.py
├── args.py
├── utils.py
├── README.md
├── result_count/
└── figures/
```

| File | Description |
|---|---|
| `run_station_pair_count.py` | Main script for scanning station-pair availability over a specified time range. |
| `mseeds1_count.py` | Identifies available station pairs within a specified distance for an individual day. |
| `plot_station_pair_count.py` | Loads station-pair files and generates daily and annual availability figures. |
| `args.py` | Defines command-line arguments for station-pair counting. |
| `utils.py` | Provides cloud data scanning, station selection, metadata matching, and spatial neighbor search functions. |
| `result_count/` | Directory containing daily station-pair files. |
| `figures/` | Directory containing generated figures and CSV files. |

## Installation

Install the required Python packages:

```bash
pip install numpy pandas matplotlib fsspec s3fs gcsfs pyproj scikit-learn obspy scipy tqdm
```

An internet connection and access to the required cloud storage resources are necessary for station-pair counting. Visualization can be performed offline using previously generated station-pair files.

## Data Sources

Continuous waveform availability is retrieved from the following AWS S3 archives:

- NCEDC: `s3://ncedc-pds/continuous_waveforms/`
- SCEDC: `s3://scedc-pds/continuous_waveforms/`

Station metadata are retrieved from Google Cloud Storage:

```text
gs://cctorch/ambient_noise/network/stations.csv
```

The existing processed waveform archive is also scanned:

```text
gs://cctorch/ambient_noise/waveforms
```

These paths are configured in `utils.py` and can be modified as needed.

## Step 1: Count Available Station Pairs

Run `run_station_pair_count.py` from the repository directory.

```bash
python run_station_pair_count.py \
    --year_start 2008 \
    --year_end 2025 \
    --jday_start 1 \
    --jday_end 365 \
    --knn_dist 300
```

### Command-Line Arguments

| Argument | Description |
|---|---|
| `--year_start` | Starting year |
| `--year_end` | Ending year |
| `--jday_start` | Starting Julian day (day of year) |
| `--jday_end` | Ending Julian day (day of year) |
| `--knn_dist` | Maximum interstation distance in kilometers |

The starting and ending years are inclusive.

For a single-year scan, `jday_start` and `jday_end` define the scanning period.

For a multiple-year scan, the current implementation scans complete calendar years, including leap days, regardless of the specified Julian day range.

### Example 1: Scan a Single Day

Identify station pairs within 300 km on January 1, 2024:

```bash
python run_station_pair_count.py \
    --year_start 2024 \
    --year_end 2024 \
    --jday_start 1 \
    --jday_end 1 \
    --knn_dist 300
```

### Example 2: Scan an Entire Year

Identify station pairs within 300 km throughout 2024:

```bash
python run_station_pair_count.py \
    --year_start 2024 \
    --year_end 2024 \
    --jday_start 1 \
    --jday_end 366 \
    --knn_dist 300
```

Note that 2024 is a leap year.

### Example 3: Scan Multiple Years

Identify station pairs within 500 km from 2008 to 2025:

```bash
python run_station_pair_count.py \
    --year_start 2008 \
    --year_end 2025 \
    --jday_start 1 \
    --jday_end 365 \
    --knn_dist 500
```

### Example 4: Scan Multiple Distance Thresholds

Evaluate station-pair availability within 100, 200, 300, 400, and 500 km:

```bash
for dist in 100 200 300 400 500; do
    python run_station_pair_count.py \
        --year_start 2008 \
        --year_end 2025 \
        --jday_start 1 \
        --jday_end 365 \
        --knn_dist "$dist"
done
```

The resulting station-pair files are stored separately for each distance threshold.

### Station-Pair Selection Workflow

For each day, `run_station_pair_count.py` calls `mseeds1_count.py` to perform the following operations:

1. Scan continuous waveform files from NCEDC and SCEDC.
2. Parse network, station, location, instrument, and component information.
3. Filter waveform files using valid instrument and component codes.
4. Merge waveform availability with station metadata.
5. Select one entry per network and station according to location and instrument priorities.
6. Project station coordinates using an azimuthal equidistant (AEQD) projection.
7. Identify station pairs within the specified maximum distance using a radius-neighbor search.
8. Save the resulting station-pair indices to a text file.

The accepted instrument codes are:

```python
valid_instruments = ["HH", "BH", "EH", "SH", "DP", "EP", "HN"]
```

The accepted component codes are:

```python
valid_components = ["3", "2", "1", "E", "N", "Z"]
```

### Output Files

Daily station-pair files are automatically saved under:

```text
result_count/{knn_dist}/pairs1_{year}_{jday}.txt
```

Example directory structure:

```text
result_count/
├── 100/
│   ├── pairs1_2024_001.txt
│   ├── pairs1_2024_002.txt
│   └── ...
├── 200/
├── 300/
├── 400/
└── 500/
```

Each file contains station-pair indices:

```text
0,0
0,1
0,5
1,1
1,5
2,2
```

Each row represents a station pair within the specified distance threshold.

The condition `i <= j` prevents duplicate counting of symmetric station pairs. Self-pairs (`i == j`) are included in the current implementation.

To count the number of station pairs for a specific day:

```bash
wc -l result_count/300/pairs1_2024_001.txt
```

## Step 2: Plot Station-Pair Availability

After generating the station-pair files, use `plot_station_pair_count.py` to load the results and generate daily and annual availability figures.

### Basic Usage

```bash
python plot_station_pair_count.py \
    --input_dir result_count
```

By default, the script loads station-pair counts for distance thresholds of 100, 200, 300, 400, and 500 km.

Two figures are generated:

1. Daily number of available seismic station pairs.
2. Annual accumulated number of available seismic station pairs.

### Command-Line Arguments

| Argument | Default | Description |
|---|---|---|
| `--input_dir` | `result_count` | Directory containing station-pair files |
| `--km` | `100 200 300 400 500` | Distance thresholds in kilometers |
| `--start_date` | `None` | Beginning of the analysis period (YYYY-MM-DD) |
| `--end_date` | `None` | End of the analysis period (YYYY-MM-DD) |
| `--daily_start` | `None` | Beginning of the displayed daily plot |
| `--daily_end` | `None` | End of the displayed daily plot |
| `--save_dir` | `None` | Directory for saving figures and CSV files |
| `--dpi` | `300` | Figure resolution |
| `--no_show` | Disabled | Disable interactive figure display |
| `--exclude_self_pairs` | Disabled | Exclude station self-pairs |

### Example 1: Plot All Available Data

```bash
python plot_station_pair_count.py \
    --input_dir result_count
```

### Example 2: Specify an Analysis Period

```bash
python plot_station_pair_count.py \
    --input_dir result_count \
    --start_date 2008-01-01 \
    --end_date 2026-07-31
```

The specified date range applies to both daily and annual station-pair counts.

### Example 3: Plot Selected Distance Thresholds

```bash
python plot_station_pair_count.py \
    --input_dir result_count \
    --km 100 300 500
```

### Example 4: Zoom into a Specific Period

```bash
python plot_station_pair_count.py \
    --input_dir result_count \
    --start_date 2008-01-01 \
    --end_date 2026-07-31 \
    --daily_start 2020-12-22 \
    --daily_end 2021-01-01
```

The daily plot is restricted to the specified zoom period, while the annual plot retains the full analysis period.

### Example 5: Save Figures and CSV Files

```bash
python plot_station_pair_count.py \
    --input_dir result_count \
    --start_date 2008-01-01 \
    --end_date 2026-07-31 \
    --save_dir figures \
    --dpi 300
```

To save the results without displaying the figures:

```bash
python plot_station_pair_count.py \
    --input_dir result_count \
    --save_dir figures \
    --no_show
```

### Example 6: Exclude Self-Pairs

To count only pairs between distinct stations:

```bash
python plot_station_pair_count.py \
    --input_dir result_count \
    --exclude_self_pairs \
    --save_dir figures
```

This does not require regenerating the original station-pair files.

### Example 7: Load Results from an External Directory

Station-pair files do not need to be stored within the repository.

```bash
python plot_station_pair_count.py \
    --input_dir /path/to/station_count \
    --save_dir figures
```

The input directory must contain subdirectories corresponding to the requested distance thresholds.

## Visualization Outputs

When `--save_dir` is specified, the following files are generated:

```text
figures/
├── daily_station_pair_count.png
├── annual_station_pair_count.png
├── daily_station_pair_count.csv
└── annual_station_pair_count.csv
```

### Daily Station-Pair Counts

The daily figure shows the temporal variation in available station pairs for each cumulative distance threshold.

The corresponding CSV contains:

| Column | Description |
|---|---|
| `date` | Observation date |
| `pair_count` | Number of available station pairs |
| `distance_km` | Maximum interstation distance |

Missing dates are preserved as gaps in the daily figure rather than treated as zero station-pair availability.

### Annual Station-Pair Counts

The annual figure shows accumulated daily station-pair counts for each calendar year and distance threshold.

The corresponding CSV contains:

| Column | Description |
|---|---|
| `year` | Calendar year |
| `pair_count` | Sum of daily station-pair counts |
| `available_days` | Number of successfully loaded daily records |
| `distance_km` | Maximum interstation distance |

Annual accumulated station-pair counts are calculated as:

$$
N_{\mathrm{annual}}(R)
=
\sum_{d \in \mathrm{year}} N_{\mathrm{daily}}(d,R)
$$

where $R$ is the maximum interstation distance.

These accumulated counts represent station-pair-days rather than the number of unique station pairs.

## Complete Workflow Example

The following example scans station-pair availability for five distance thresholds from 2008 to 2025 and subsequently generates figures and CSV files.

```bash
# Step 1: Count station pairs

for dist in 100 200 300 400 500; do
    python run_station_pair_count.py \
        --year_start 2008 \
        --year_end 2025 \
        --jday_start 1 \
        --jday_end 365 \
        --knn_dist "$dist"
done

# Step 2: Generate figures and CSV files

python plot_station_pair_count.py \
    --input_dir result_count \
    --km 100 200 300 400 500 \
    --start_date 2008-01-01 \
    --end_date 2025-12-31 \
    --save_dir figures \
    --dpi 300 \
    --no_show
```

## Important Notes

- Station-pair availability is estimated from waveform file availability in the cloud archives. Waveform completeness and data quality are not evaluated.
- Distance thresholds are cumulative. For example, the 300 km results include all station pairs within 100 and 200 km.
- Interstation distances are calculated using projected coordinates rather than exact pairwise geodesic distances.
- Self-pairs are included by default and can be excluded during visualization.
- Station-pair indices are generated independently for each day and may not correspond to the same stations across different days.
- Annual counts represent accumulated station-pair-days, not unique station pairs.
- Annual totals depend on the number of available daily records. Incomplete years should be interpreted accordingly.
- Existing output files are overwritten when the same date and distance threshold are processed again.
- Station availability depends on waveform archive coverage and corresponding station metadata.
- The current counting script scans the processed GCS waveform archive but does not exclude previously processed waveforms.

## Acknowledgments

This workflow is adapted and extended from [CCTorch](https://github.com/AI4EPS/CCTorch), originally developed by Weiqiang Zhu.

Continuous seismic waveform data are provided by the Northern California Earthquake Data Center (NCEDC) and Southern California Earthquake Data Center (SCEDC).
