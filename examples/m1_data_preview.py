"""A data-quality preview before the candlestick renderer is introduced."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402

from chartforge.aggregate import aggregate_bars  # noqa: E402
from chartforge.data import generate_demo  # noqa: E402


def main():
    bars = aggregate_bars(generate_demo(3600, seed=19), "15m")
    with plt.rc_context(
        {"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False}
    ):
        fig, ax = plt.subplots(figsize=(12, 5), dpi=140)
        ax.plot(range(len(bars)), bars.close, color="#0f766e", linewidth=1.5)
        ax.set(
            title="CHART FORGE / DATA PREVIEW",
            xlabel="Observed 15-minute bars",
            ylabel="Price (fictional units)",
        )
        ax.grid(axis="y", alpha=0.15)
        fig.text(0.125, 0.02, "Synthetic example · seed 19 · no external data", fontsize=9)
        output = Path(__file__).resolve().parents[1] / "gallery" / "m1_data_preview.png"
        output.parent.mkdir(exist_ok=True)
        fig.savefig(output, metadata={"Software": "Chart Forge"})
        plt.close(fig)


if __name__ == "__main__":
    main()
