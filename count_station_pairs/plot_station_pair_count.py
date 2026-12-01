import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from pathlib import Path
from datetime import datetime
from matplotlib.ticker import StrMethodFormatter


# ========================================================
# Command-line arguments
# ========================================================

def parse_args():

    parser = argparse.ArgumentParser(
        description="Load and plot seismic station-pair counts."
    )

    parser.add_argument(
        "--input_dir",
        type=str,
        default="result_count",
        help="Directory containing station-pair count files"
    )

    parser.add_argument(
        "--km",
        type=int,
        nargs="+",
        default=[100, 200, 300, 400, 500],
        help="Interstation distance thresholds in km"
    )

    parser.add_argument(
        "--start_date",
        type=str,
        default=None,
        help="Start date (YYYY-MM-DD)"
    )

    parser.add_argument(
        "--end_date",
        type=str,
        default=None,
        help="End date (YYYY-MM-DD)"
    )

    parser.add_argument(
        "--daily_start",
        type=str,
        default=None,
        help="Start date for zooming into the daily plot"
    )

    parser.add_argument(
        "--daily_end",
        type=str,
        default=None,
        help="End date for zooming into the daily plot"
    )

    parser.add_argument(
        "--save_dir",
        type=str,
        default=None,
        help="Directory for saving figures and CSV files"
    )

    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="Figure resolution"
    )

    parser.add_argument(
        "--no_show",
        action="store_true",
        help="Do not display figures"
    )

    parser.add_argument(
        "--exclude_self_pairs",
        action="store_true",
        help="Exclude station self-pairs (i == j)"
    )

    return parser.parse_args()


# ========================================================
# Load daily station-pair counts
# ========================================================

def load_count(
    input_dir,
    km,
    start_date=None,
    end_date=None,
    exclude_self_pairs=False
):

    folder = Path(input_dir).expanduser() / str(km)

    if not folder.is_dir():
        raise FileNotFoundError(
            f"Directory not found: {folder}"
        )

    files = sorted(folder.glob("pairs1_*.txt"))

    if not files:
        raise FileNotFoundError(
            f"No station-pair files found in {folder}"
        )

    results = []

    for file in files:

        try:

            _, year, jday = file.stem.split("_")

            date = datetime.strptime(
                f"{year} {jday}",
                "%Y %j"
            )

            if date.year != int(year):
                raise ValueError("Invalid Julian day")

            # --------------------------------------------
            # Filter by date
            # --------------------------------------------

            if start_date is not None:

                if date < pd.Timestamp(start_date):
                    continue

            if end_date is not None:

                if date > pd.Timestamp(end_date):
                    continue

            # --------------------------------------------
            # Count station pairs
            # --------------------------------------------

            with open(file, "r") as f:

                if exclude_self_pairs:

                    n_pairs = 0

                    for line in f:

                        if not line.strip():
                            continue

                        i, j = map(int, line.strip().split(","))

                        if i != j:
                            n_pairs += 1

                else:

                    n_pairs = sum(
                        1 for line in f if line.strip()
                    )

            results.append({
                "date": date,
                "pair_count": n_pairs
            })

        except Exception as e:

            print(f"Error processing {file}: {e}")

    df = pd.DataFrame(
        results,
        columns=["date", "pair_count"]
    )

    if df.empty:

        raise ValueError(
            f"No valid station-pair records for {km} km"
        )

    df = df.sort_values("date").reset_index(drop=True)

    print(
        f"Within {km} km: "
        f"{len(df):,} days, "
        f"{df['pair_count'].sum():,} accumulated pairs"
    )

    return df


# ========================================================
# Calculate annual accumulated station-pair counts
# ========================================================

def bin_accumulate_pair(df):

    annual_df = (
        df.assign(year=df["date"].dt.year)
        .groupby("year", as_index=False)
        .agg(
            pair_count=("pair_count", "sum"),
            available_days=("pair_count", "size")
        )
    )

    return annual_df


# ========================================================
# Load all distance thresholds
# ========================================================

def load_all_counts(
    input_dir,
    km_lst,
    start_date=None,
    end_date=None,
    exclude_self_pairs=False
):

    daily_counts = {}
    annual_counts = {}

    for km in km_lst:

        df = load_count(
            input_dir=input_dir,
            km=km,
            start_date=start_date,
            end_date=end_date,
            exclude_self_pairs=exclude_self_pairs
        )

        annual_df = bin_accumulate_pair(df)

        daily_counts[km] = df
        annual_counts[km] = annual_df

    return daily_counts, annual_counts


# ========================================================
# Common figure formatting
# ========================================================

def format_axis(ax):

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.tick_params(
        axis="both",
        which="major",
        labelsize=12,
        direction="out",
        length=5,
        width=0.8
    )

    ax.yaxis.set_major_formatter(
        StrMethodFormatter("{x:,.0f}")
    )


# ========================================================
# Save or display figure
# ========================================================

def finalize_figure(
    fig,
    filename,
    save_dir=None,
    dpi=300,
    show=True
):

    if save_dir is not None:

        save_dir = Path(save_dir).expanduser()

        save_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        output_file = save_dir / filename

        fig.savefig(
            output_file,
            dpi=dpi,
            bbox_inches="tight",
            facecolor="white"
        )

        print(f"Saved: {output_file}")

    if show:
        plt.show()

    plt.close(fig)


# ========================================================
# Plot daily station-pair counts
# ========================================================

def plot_daily_counts(
    daily_counts,
    color_dic,
    start_date=None,
    end_date=None,
    save_dir=None,
    dpi=300,
    show=True
):

    fig, ax = plt.subplots(
        figsize=(12, 4),
        dpi=dpi,
        constrained_layout=True
    )

    for km, df in daily_counts.items():

        # Preserve missing dates as NaN
        daily = (
            df.set_index("date")["pair_count"]
            .asfreq("D")
        )

        ax.plot(
            daily.index,
            daily.values,
            color=color_dic[km],
            label=f"Within {km} km",
            marker="o",
            markersize=2,
            linewidth=1
        )

    # ====================================================
    # Date limits
    # ====================================================

    xmin = min(
        df["date"].min()
        for df in daily_counts.values()
    )

    xmax = max(
        df["date"].max()
        for df in daily_counts.values()
    )

    if start_date is not None:
        xmin = pd.Timestamp(start_date)

    if end_date is not None:
        xmax = pd.Timestamp(end_date)

    if xmin > xmax:
        raise ValueError("Invalid daily plotting date range")

    if xmin == xmax:

        ax.set_xlim(
            xmin - pd.Timedelta(days=1),
            xmax + pd.Timedelta(days=1)
        )

    else:

        ax.set_xlim(xmin, xmax)

    ax.set_ylim(bottom=0)

    # ====================================================
    # Labels and title
    # ====================================================

    ax.set_xlabel("Date", fontsize=14)

    ax.set_ylabel(
        "Available Station Pairs",
        fontsize=14
    )

    ax.set_title(
        "Available Seismic Station Pairs in California",
        fontsize=18,
        pad=12
    )

    # ====================================================
    # Automatic date formatting
    # ====================================================

    locator = mdates.AutoDateLocator(
        minticks=5,
        maxticks=12
    )

    ax.xaxis.set_major_locator(locator)

    ax.xaxis.set_major_formatter(
        mdates.ConciseDateFormatter(locator)
    )

    format_axis(ax)

    ax.legend(
        loc="upper left",
        fontsize=11,
        frameon=False
    )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.25
    )

    finalize_figure(
        fig,
        filename="daily_station_pair_count.png",
        save_dir=save_dir,
        dpi=dpi,
        show=show
    )


# ========================================================
# Plot annual accumulated station-pair counts
# ========================================================

def plot_annual_counts(
    annual_counts,
    color_dic,
    save_dir=None,
    dpi=300,
    show=True
):

    fig, ax = plt.subplots(
        figsize=(12, 4.5),
        dpi=dpi,
        constrained_layout=True
    )

    # Plot larger distance thresholds first

    km_lst = sorted(
        annual_counts.keys(),
        reverse=True
    )

    for km in km_lst:

        df = annual_counts[km]

        total_pairs = int(
            df["pair_count"].sum()
        )

        ax.bar(
            df["year"],
            df["pair_count"],
            color=color_dic[km],
            width=0.8,
            label=(
                f"Within {km} km "
                f"(total={total_pairs:,})"
            )
        )

    # ====================================================
    # Year range
    # ====================================================

    year_min = min(
        df["year"].min()
        for df in annual_counts.values()
    )

    year_max = max(
        df["year"].max()
        for df in annual_counts.values()
    )

    ax.set_xticks(
        np.arange(year_min, year_max + 1)
    )

    ax.set_xlim(
        year_min - 0.6,
        year_max + 0.6
    )

    ax.set_ylim(bottom=0)

    # ====================================================
    # Labels and title
    # ====================================================

    ax.set_xlabel("Year", fontsize=14)

    ax.set_ylabel(
        "Accumulated Station Pairs",
        fontsize=14
    )

    ax.set_title(
        "Annual Number of Available Seismic Station Pairs in California",
        fontsize=18,
        pad=12
    )

    format_axis(ax)

    ax.tick_params(
        axis="x",
        labelrotation=45
    )

    ax.legend(
        loc="upper left",
        fontsize=10,
        frameon=False
    )

    finalize_figure(
        fig,
        filename="annual_station_pair_count.png",
        save_dir=save_dir,
        dpi=dpi,
        show=show
    )


# ========================================================
# Save daily and annual counts as CSV
# ========================================================

def save_counts(
    daily_counts,
    annual_counts,
    save_dir
):

    save_dir = Path(save_dir).expanduser()

    save_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    daily_df = pd.concat(
        [
            df.assign(distance_km=km)
            for km, df in daily_counts.items()
        ],
        ignore_index=True
    )

    annual_df = pd.concat(
        [
            df.assign(distance_km=km)
            for km, df in annual_counts.items()
        ],
        ignore_index=True
    )

    daily_df.to_csv(
        save_dir / "daily_station_pair_count.csv",
        index=False
    )

    annual_df.to_csv(
        save_dir / "annual_station_pair_count.csv",
        index=False
    )

    print("Daily and annual CSV files saved.")


# ========================================================
# Main
# ========================================================

def main():

    args = parse_args()

    km_lst = sorted(set(args.km))

    if any(km <= 0 for km in km_lst):
        raise ValueError("Distance thresholds must be positive")

    if args.start_date and args.end_date:

        if pd.Timestamp(args.start_date) > pd.Timestamp(args.end_date):
            raise ValueError("Invalid date range")

    if args.no_show and args.save_dir is None:
        raise ValueError("--no_show requires --save_dir")

    # Preserve the original colors

    color_dic = {
        100: "k",
        200: "b",
        300: "g",
        400: "#FDB515",
        500: "r"
    }

    # Assign colors for additional distances

    cmap = plt.get_cmap("tab10")

    for i, km in enumerate(km_lst):

        if km not in color_dic:
            color_dic[km] = cmap(i % 10)

    # ====================================================
    # Load data
    # ====================================================

    daily_counts, annual_counts = load_all_counts(
        input_dir=args.input_dir,
        km_lst=km_lst,
        start_date=args.start_date,
        end_date=args.end_date,
        exclude_self_pairs=args.exclude_self_pairs
    )

    # ====================================================
    # Plot daily counts
    # ====================================================

    plot_daily_counts(
        daily_counts=daily_counts,
        color_dic=color_dic,
        start_date=args.daily_start,
        end_date=args.daily_end,
        save_dir=args.save_dir,
        dpi=args.dpi,
        show=not args.no_show
    )

    # ====================================================
    # Plot annual counts
    # ====================================================

    plot_annual_counts(
        annual_counts=annual_counts,
        color_dic=color_dic,
        save_dir=args.save_dir,
        dpi=args.dpi,
        show=not args.no_show
    )

    # ====================================================
    # Save CSV files
    # ====================================================

    if args.save_dir is not None:

        save_counts(
            daily_counts,
            annual_counts,
            args.save_dir
        )

    print("Plotting completed.")


if __name__ == "__main__":
    main()
