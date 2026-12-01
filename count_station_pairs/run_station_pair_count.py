import os
from args import parse_args
import pandas as pd
import fsspec
import os

from datetime import datetime

args = parse_args()

if __name__ == "__main__":
    year_start = args.year_start
    year_end = args.year_end
    jday_start = args.jday_start
    jday_end = args.jday_end
    knn_dist = args.knn_dist

    for year in range(year_start, year_end + 1):
        jday_start_date = datetime.strptime(f"{year}_{jday_start:03d}", '%Y_%j').strftime('%m-%d')
        jday_end_date = datetime.strptime(f"{year}_{jday_end:03d}", '%Y_%j').strftime('%m-%d')

        # get how many days in the year
        if year_start == year_end:
            jdays = pd.date_range(start=f"{year}-{jday_start_date}", end=f"{year}-{jday_end_date}").strftime("%j").tolist()
        else:
            jdays = pd.date_range(start=f"{year}-01-01", end=f"{year}-12-31").strftime("%j").tolist()

        print(f"{jdays = }")

        for jday in jdays:
            cmd = f"python mseeds1_count.py --year {year} --jday {jday} --knn_dist {knn_dist}"
            print(cmd)
            os.system(cmd)
