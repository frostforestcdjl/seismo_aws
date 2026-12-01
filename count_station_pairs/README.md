# California Seismic Station Pair Count

This repository provides a workflow for estimating the daily number of available seismic station pairs in California within a specified interstation distance using continuous waveform archives from the Northern California Earthquake Data Center (NCEDC) and Southern California Earthquake Data Center (SCEDC).

The workflow is designed to evaluate potential station-pair availability for large-scale ambient noise cross-correlation and seismic velocity monitoring.

## Repository Structure

```text
.
├── run_station_pair_count.py
├── mseeds1_count.py
├── args.py
├── utils.py
├── README.md
└── result_count/
```

- `run_station_pair_count.py`: Main script for scanning station pairs over a specified time range.
- `mseeds1_count.py`: Scans available waveform files and identifies station pairs within a specified distance for an individual day.
- `args.py`: Defines command-line arguments.
- `utils.py`: Provides functions for cloud data scanning, station selection, metadata matching, and spatial neighbor searches.
- `result_count/`: Output directory, automatically created during execution.

## Installation

Install the required Python packages:

```bash
pip install numpy pandas fsspec s3fs gcsfs pyproj scikit-learn obspy scipy tqdm
```

An internet connection and access to the required cloud storage resources are necessary.

## Data Sources

Continuous waveform availability is retrieved from the following AWS S3 archives:

- NCEDC: `s3://ncedc-pds/continuous_waveforms/`
- SCEDC: `s3://scedc-pds/continuous_waveforms/`

Station metadata are retrieved from Google Cloud Storage:

```text
gs://cctorch/ambient_noise/network/stations.csv
```

The script also scans the existing waveform archive at:

```text
gs://cctorch/ambient_noise/waveforms
```

These paths are configured in `utils.py` and can be modified as needed.

## Usage

The main script is `run_station_pair_count.py`.

Run the script from the repository directory:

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

### Example 4: Scan Multiple Interstation Distances

To evaluate station-pair availability for different maximum interstation distances:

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

## Processing Workflow

For each day, `run_station_pair_count.py` calls `mseeds1_count.py` to perform the following steps:

1. Scan available continuous waveform files from NCEDC and SCEDC.
2. Parse network, station, location, instrument, and component information.
3. Select valid instrument and component codes.
4. Merge waveform availability with station metadata.
5. Select one entry per network and station according to location and instrument priorities.
6. Convert station coordinates using an azimuthal equidistant (AEQD) projection.
7. Identify neighboring stations within the specified distance using a radius-neighbor search.
8. Save the resulting station-pair indices to a text file.

The accepted instrument codes are:

```python
valid_instruments = ["HH", "BH", "EH", "SH", "DP", "EP", "HN"]
```

The accepted component codes are:

```python
valid_components = ["3", "2", "1", "E", "N", "Z"]
```

## Output Files

The output files are automatically saved under:

```text
result_count/{knn_dist}/pairs1_{year}_{jday}.txt
```

For example:

```text
result_count/
├── 100/
│   ├── pairs1_2024_001.txt
│   ├── pairs1_2024_002.txt
│   └── ...
├── 300/
│   ├── pairs1_2024_001.txt
│   ├── pairs1_2024_002.txt
│   └── ...
└── 500/
    ├── pairs1_2024_001.txt
    ├── pairs1_2024_002.txt
    └── ...
```

Each text file contains station-pair indices in the following format:

```text
0,0
0,1
0,5
1,1
1,5
2,2
...
```

Each row represents a station pair within the specified maximum interstation distance.

The condition `i <= j` is used to avoid counting symmetric station pairs twice. Self-pairs (`i == j`) are included in the current implementation.

## Count Daily Station Pairs

The number of lines in each output file represents the number of identified pairs, including self-pairs.

To count station pairs for a specific day:

```bash
wc -l result_count/300/pairs1_2024_001.txt
```

To count station pairs for all available days:

```python
import pandas as pd

from pathlib import Path
from datetime import datetime

knn_dist = 300

output_dir = Path(f"result_count/{knn_dist}")

results = []

for file in sorted(output_dir.glob("pairs1_*.txt")):

    _, year, jday = file.stem.split("_")

    date = datetime.strptime(
        f"{year}_{jday}",
        "%Y_%j"
    )

    with open(file, "r") as f:
        pair_count = sum(1 for line in f if line.strip())

    results.append({
        "date": date,
        "pair_count": pair_count
    })

df = pd.DataFrame(
    results,
    columns=["date", "pair_count"]
).sort_values("date")

df.to_csv(
    f"station_pair_count_{knn_dist}km.csv",
    index=False
)

print(df)
```

## Important Notes

- Station-pair availability is estimated from waveform file availability in the cloud archives. Waveform completeness and data quality are not evaluated.
- The maximum interstation distance is a cumulative distance threshold rather than a distance interval.
- Self-pairs are included. To exclude self-pairs, change `i <= j` to `i < j` in `mseeds1_count.py`.
- Station-pair indices are generated independently for each day and may not correspond to the same stations across different days.
- Interstation distances are calculated using projected coordinates.
- Existing output files are overwritten when the same date and distance threshold are processed again.
- Station availability depends on both waveform archive coverage and the availability of corresponding station metadata.

## Acknowledgments

This workflow is adapted from [CCTorch](https://github.com/AI4EPS/CCTorch), originally developed by Weiqiang Zhu.

Continuous seismic waveform data are provided by NCEDC and SCEDC.
