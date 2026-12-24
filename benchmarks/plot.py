"""Regenerate the four rate-distortion panels from the published CSV."""

import csv
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

FOLDER = Path(__file__).resolve().parents[1] / "docs/algorithms"
SERIES = {
    "HistogramShifting": ("Histogram shifting", "#8c4a0d", "s"),
    "DifferenceExpansion": ("Difference expansion", "#a13261", "^"),
    "PredictionErrorExpansion": ("Prediction-error expansion", "#00665a", "o"),
    "PixelValueOrdering": ("Pixel-value ordering", "#254fac", "D"),
}


def main():
    with (FOLDER / "results.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    mpl.rcParams.update({"svg.hashsalt": "rdh", "svg.fonttype": "none"})
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex=True, sharey=True)
    for ax, image in zip(axes.flat, ("Boat", "Hills", "Ramp", "Tiles"), strict=True):
        for name, (label, colour, marker) in SERIES.items():
            points = [
                (float(r["bpp"]), float(r["psnr_db"]))
                for r in rows
                if r["image"] == image and r["method"] == name and r["psnr_db"]
            ]
            x = [p[0] for p in points]
            y = [p[1] for p in points]
            ax.plot(x, y, marker=marker, color=colour, label=label, markersize=5)
        ax.set_title(image, loc="left", fontweight="bold")
        ax.set_xscale("log")
        ax.set_xticks(
            [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1],
            labels=["0.01", "0.02", "0.05", "0.1", "0.2", "0.5", "1"],
        )
        ax.grid(color="#e0e7eb")
        ax.spines[["top", "right"]].set_visible(False)
    fig.subplots_adjust(top=0.83, bottom=0.13, left=0.09, wspace=0.10, right=0.97)
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(),
        loc="upper center",
        ncol=2,
        frameon=False,
        fontsize=12,
    )
    fig.supxlabel("Payload (bits per pixel, log scale)", y=0.035)
    fig.supylabel("PSNR (dB)")
    target = FOLDER / "rates.svg"
    fig.savefig(target, metadata={"Date": None})
    lines = target.read_text(encoding="utf-8").splitlines()
    target.write_text("".join(line.rstrip() + "\n" for line in lines), encoding="utf-8")


if __name__ == "__main__":
    main()
