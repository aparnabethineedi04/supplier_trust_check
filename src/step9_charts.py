"""Step 9. Charts for the README. All numbers come from the saved result files."""

import logging

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from config import BERRY, GREY, HONEY, IMAGES, INK, LIGHT, MID, NAVY, OCEAN, OUTPUTS, POWERBI_DATA
from scoring import FILING_ORDER, HIGH_FROM, MEDIUM_FROM, NEVER, SILENT, UP_TO_DATE

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
plt.rcParams.update(
    {
        "font.family": ["Carlito", "Calibri", "Segoe UI", "DejaVu Sans"],
        "font.size": 13,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": MID,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": LIGHT,
        "axes.unicode_minus": False,
        "figure.dpi": 150,
        "savefig.dpi": 150,
    }
)
BAND_COLOURS = {"Low": OCEAN, "Medium": HONEY, "High": BERRY}


def finish(fig, name, title, subtitle):
    height = fig.get_figheight()
    fig.suptitle(
        title,
        x=0.012,
        y=1 - 0.09 / height,
        ha="left",
        va="top",
        fontsize=19,
        fontweight="bold",
        color=NAVY,
    )
    fig.text(0.012, 1 - 0.48 / height, subtitle, ha="left", va="top", fontsize=13, color=GREY)
    fig.savefig(IMAGES / f"{name}.png", facecolor="white", metadata={"Software": None})
    plt.close(fig)


def the_test():
    """How the project knows the answer: two copies of the same register."""
    chosen = pd.read_csv(OUTPUTS / "company_selection.csv").set_index("rule")["left"]
    bands = pd.read_csv(OUTPUTS / "score_by_band.csv")
    companies = chosen.iloc[-1]
    fig, ax = plt.subplots(figsize=(11, 3.7))
    fig.subplots_adjust(left=0.012, right=0.988, top=0.77, bottom=0.03)
    ax.set(xlim=(0, 110), ylim=(0, 27))
    ax.axis("off")
    boxes = [
        (0, 27, "31 January 2020", f"{companies:,} companies\nare active in the register", NAVY),
        (41.5, 27, "Score", "Only facts from 2020:\naccounts, capital and age", OCEAN),
        (83, 27, "18 October 2026", "The register shows\nwho closed", BERRY),
    ]
    for x, width, head, body, colour in boxes:
        ax.add_patch(
            FancyBboxPatch(
                (x + 0.6, 1),
                width - 1.2,
                24,
                boxstyle="round,pad=0,rounding_size=1.6",
                facecolor="white",
                edgecolor=colour,
                lw=2,
            )
        )
        ax.text(
            x + width / 2,
            20.4,
            head,
            ha="center",
            va="center",
            fontsize=16,
            fontweight="bold",
            color=colour,
        )
        ax.text(x + width / 2, 9.5, body, ha="center", va="center", fontsize=13.5, linespacing=1.45)
    for start, end, text in ((27.6, 41, "look up"), (69.1, 82.5, "6.7 years later")):
        ax.add_patch(
            FancyArrowPatch(
                (start, 11), (end, 11), arrowstyle="-|>", mutation_scale=18, color=GREY, lw=1.6
            )
        )
        ax.text((start + end) / 2, 14.5, text, ha="center", fontsize=12, color=GREY)
    low, high = bands["closure_rate"].iloc[0], bands["closure_rate"].iloc[-1]
    finish(
        fig,
        "01_the_test",
        "Score companies with old facts, then look up what happened",
        f"Two copies of the Indian company register. Low risk companies closed in {low:.0%} of the cases, "
        f"high risk companies in {high:.0%}.",
    )


def supplier_dots():
    """The example list from the report, one dot per supplier."""
    s = pd.read_csv(POWERBI_DATA / "supplier_list.csv").sort_values("check_first")
    rows = 20
    place = np.arange(len(s))
    x, y = place // rows, rows - 1 - place % rows
    x = x + (x >= 100 // rows) * 0.9
    closed = s["closed"].to_numpy() == 1
    fig, ax = plt.subplots(figsize=(11, 5.3))
    fig.subplots_adjust(left=0.012, right=0.988, top=0.8, bottom=0.02)
    ax.scatter(x[~closed], y[~closed], s=62, color="#C9D6DD", linewidth=0)
    ax.scatter(x[closed], y[closed], s=62, color=BERRY, linewidth=0)
    ax.add_patch(
        FancyBboxPatch(
            (-0.62, -0.7),
            5.24,
            20.4,
            boxstyle="round,pad=0,rounding_size=0.5",
            facecolor="none",
            edgecolor=NAVY,
            lw=1.8,
        )
    )
    found = int(closed[:100].sum())
    ax.text(
        -0.5,
        -1.35,
        f"First 100 checks: {found} closed",
        fontsize=13.5,
        fontweight="bold",
        color=NAVY,
        va="top",
    )
    ax.text(
        50.5,
        -1.35,
        f"Other 900: {int(closed[100:].sum())} closed",
        fontsize=13.5,
        color=INK,
        va="top",
        ha="right",
    )
    ax.text(
        28,
        -1.35,
        "highest score  →  lowest score",
        fontsize=12.5,
        color=GREY,
        va="top",
        ha="center",
    )
    ax.set(xlim=(-1, 50.9), ylim=(-3, 20.2))
    ax.axis("off")
    finish(
        fig,
        "02_supplier_list",
        f"Checked by score, {found} of the first 100 closed. At random it would be about {closed.mean() * 100:.0f}.",
        "One example list: 1,000 companies drawn at random from the test half, sorted by score. "
        "Dark red dots closed by 2026.",
    )


def accounts_and_closure():
    t = pd.read_csv(OUTPUTS / "sql" / "q02.csv").set_index("accounts_in_2020")
    t = t.loc[FILING_ORDER[::-1]]
    notes = {
        SILENT: "seldom removed from the register",
        NEVER: "one registration year decides this",
    }
    fig, ax = plt.subplots(figsize=(10, 4.7))
    fig.subplots_adjust(left=0.24, right=0.97, top=0.79, bottom=0.05)
    colours = [MID if x in notes else OCEAN if x == UP_TO_DATE else BERRY for x in t.index]
    ax.barh(t.index, t["closed_percent"], color=colours, height=0.64)
    for y, (name, value) in enumerate(t["closed_percent"].items()):
        ax.text(value + 0.6, y, f"{value:.0f}%", va="center", fontweight="bold")
        ax.text(value + 4.4, y, notes.get(name, ""), va="center", color=GREY, fontsize=12)
    ax.set(xlim=(0, 52), xticks=[])
    ax.grid(visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    times = t.loc["Two years behind", "closed_percent"] / t.loc[UP_TO_DATE, "closed_percent"]
    finish(
        fig,
        "03_accounts_and_closure",
        f"Accounts two years behind: {times:.0f} times the closure rate",
        "Share of companies closed by October 2026, by the state of their accounts in January 2020",
    )


def warning_signs():
    """Every small dot is one registration year. The axis doubles from line to line."""
    t = pd.read_csv(OUTPUTS / "warning_signs.csv").set_index("sign").iloc[::-1]
    years = np.exp(pd.read_csv(OUTPUTS / "weights_by_year.csv", index_col="sign").reindex(t.index))
    lowest, highest = 0.125, 28
    fig, ax = plt.subplots(figsize=(10.5, 7))
    fig.subplots_adjust(left=0.335, right=0.975, top=0.86, bottom=0.16)
    ax.set_xscale("log", base=2)
    ax.axvline(1, color=INK, lw=1.2)
    for y, sign in enumerate(t.index):
        values = years.loc[sign].dropna().clip(lower=lowest)
        ax.scatter(values, [y] * len(values), s=26, color=MID, alpha=0.75, linewidth=0, zorder=2)
    strong = t["fair_odds"] > 2**0.5  # these signs get at least one point
    ax.scatter(
        t["plain_odds"],
        range(len(t)),
        s=80,
        facecolor="white",
        edgecolor=INK,
        linewidth=1.6,
        zorder=3,
    )
    ax.scatter(t["fair_odds"], range(len(t)), s=105, color=np.where(strong, BERRY, OCEAN), zorder=4)
    odd = years.loc["Never filed accounts", "2017"]
    row = list(t.index).index("Never filed accounts")
    ax.annotate("2017", (odd, row), (odd, row + 0.52), ha="center", fontsize=12, color=INK)
    ticks = [0.125, 0.25, 0.5, 1, 2, 4, 8, 16]
    ax.set_xticks(
        ticks, ["⅛ or less", "¼", "½", "same", "2 times", "4 times", "8 times", "16 times"]
    )
    ax.minorticks_off()
    ax.set_yticks(range(len(t)), t.index)
    ax.set(xlim=(lowest * 0.88, highest), ylim=(-0.7, len(t) - 0.3))
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    handles = [
        ax.scatter(
            [], [], s=80, facecolor="white", edgecolor=INK, linewidth=1.6, label="Plain comparison"
        ),
        ax.scatter([], [], s=26, color=MID, label="Similar companies, one registration year each"),
        ax.scatter(
            [], [], s=105, color=BERRY, label="Similar companies, typical year: gives points"
        ),
        ax.scatter(
            [], [], s=105, color=OCEAN, label="Similar companies, typical year: gives no points"
        ),
    ]
    fig.legend(handles=handles, frameon=False, loc="lower center", ncols=2, fontsize=12)
    finish(
        fig,
        "04_warning_signs",
        "Late accounts and little capital count. The popular signs do not.",
        "How many times higher the odds of closing are. Similar means the same accounts, capital and "
        "registration year.",
    )


def clean_up():
    t = pd.read_csv(OUTPUTS / "closure_by_filing_and_year.csv", index_col=0).reindex(FILING_ORDER)
    colours = LinearSegmentedColormap.from_list("risk", ["#F6F1F3", "#D98BA0", BERRY])
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    fig.subplots_adjust(left=0.235, right=0.985, top=0.79, bottom=0.1)
    ax.imshow(np.ma.masked_invalid(t), cmap=colours, vmin=0, vmax=0.72, aspect="auto")
    for (y, x), v in np.ndenumerate(t.to_numpy()):
        if not np.isnan(v):
            ax.text(x, y, f"{v:.0%}", ha="center", va="center", color="white" if v > 0.42 else INK)
    ax.set_xticks(range(t.shape[1]), t.columns)
    ax.set_yticks(range(len(t)), t.index)
    ax.set_xticks(np.arange(-0.5, t.shape[1]), minor=True)
    ax.set_yticks(np.arange(-0.5, len(t)), minor=True)
    ax.grid(visible=False)
    ax.grid(which="minor", color="white", lw=3)
    ax.tick_params(which="both", length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    row = FILING_ORDER.index("Never filed")
    column = list(t.columns).index("2017")
    ax.add_patch(
        plt.Rectangle(
            (column - 0.5, row - 0.5), 1, 1, fill=False, edgecolor=NAVY, lw=2.5, clip_on=False
        )
    )
    finish(
        fig,
        "05_clean_up_2017",
        "One group stands out: registered in 2017, never filed",
        "Share closed by October 2026, by registration year. Groups with fewer than 100 companies are left out.",
    )


def score_points():
    t = pd.read_csv(OUTPUTS / "score_by_points.csv")
    bands = pd.read_csv(POWERBI_DATA / "dim_points.csv").set_index("points")["band"]
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.subplots_adjust(left=0.02, right=0.985, top=0.8, bottom=0.17)
    ax.bar(
        t["points"],
        100 * t["closure_rate"],
        color=t["points"].map(bands).map(BAND_COLOURS),
        width=0.8,
    )
    for x, rate, size in zip(t["points"], t["closure_rate"], t["companies"]):
        ax.text(x, 100 * rate + 1, f"{rate:.0%}", ha="center", fontweight="bold")
        ax.text(x, -8.4, f"{size:,}", ha="center", fontsize=11, color=GREY)
    ax.set_xticks(t["points"])
    ax.set(ylim=(0, 70), yticks=[])
    ax.grid(visible=False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="x", length=0)
    ax.text(
        3.5,
        -13.2,
        "Points, and number of companies in the test half",
        ha="center",
        fontsize=12.5,
        color=GREY,
    )
    for band, x in (("Low", 1), ("Medium", 3.5), ("High", 6)):
        ax.text(x, 65, f"{band} risk", ha="center", fontsize=14, fontweight="bold", color=INK)
    for x in (MEDIUM_FROM - 0.5, HIGH_FROM - 0.5):
        ax.axvline(x, color=MID, lw=1, ls=(0, (4, 4)))
    finish(
        fig,
        "06_score_and_closure",
        "Every point roughly doubles the odds of closing",
        "Share closed by October 2026 among companies that were not used to set the points",
    )


def unseen_years():
    t = pd.read_csv(OUTPUTS / "model_comparison.csv")
    t = t[t["test"].str.endswith("left out")].assign(year=lambda x: x["test"].str[:4].astype(int))
    quality = t.pivot(index="year", columns="model", values="ranking_quality")
    fig, ax = plt.subplots(figsize=(10.5, 5))
    fig.subplots_adjust(left=0.055, right=0.83, top=0.79, bottom=0.12)
    styles = {
        "Machine learning": (HONEY, 0.61),
        "Points score": (OCEAN, 0.562),
        "Accounts only": (MID, 0.524),
    }
    for model, (colour, label_height) in reversed(styles.items()):
        ax.plot(
            quality.index,
            quality[model],
            color=colour,
            lw=3,
            marker="o",
            ms=7,
            mec="white",
            mew=1.2,
        )
        ax.text(2019.25, label_height, model, va="center", fontsize=13, color=INK)
        ax.plot([2019.12, 2019.2], [label_height] * 2, color=colour, lw=4, clip_on=False)
    ax.axhline(0.5, color=INK, lw=1.2, ls=(0, (4, 4)))
    ax.text(2009.75, 0.506, "Coin toss", fontsize=12, color=GREY)
    worst = quality.loc[2017, "Machine learning"]
    ax.annotate(
        f"{worst:.2f}, worse than\na coin toss",
        (2017, worst),
        (2015.1, 0.462),
        fontsize=12.5,
        va="center",
        arrowprops=dict(arrowstyle="-", color=GREY, shrinkB=6),
    )
    ax.set_xticks(quality.index)
    ax.set(xlim=(2009.7, 2019.1), ylim=(0.42, 0.82))
    ax.grid(axis="x", visible=False)
    finish(
        fig,
        "07_unseen_years",
        "Machine learning is better in most years and fails in one",
        "Ranking quality (area under the ROC curve) on companies from a registration year that was left out "
        "before.",
    )


def finding_curve():
    t = pd.read_csv(OUTPUTS / "supplier_lists.csv")
    t = t[t["suppliers"] == "Any company"]
    fig, ax = plt.subplots(figsize=(10.5, 5))
    fig.subplots_adjust(left=0.075, right=0.8, top=0.79, bottom=0.14)
    styles = {
        "Points score": (OCEAN, 2, "-"),
        "Late accounts first": (HONEY, 0, "-"),
        "Smallest capital first": (MID, 0, "-"),
        "Random": (GREY, 0, (0, (2, 1.4))),
    }
    for method, (colour, nudge, line) in styles.items():
        part = t[t["method"] == method]
        x, y = [0, *part["checks"]], [0, *part["closures_found"]]
        ax.plot(x, y, color=colour, lw=3, marker="o", ms=6, mec="white", mew=1, ls=line)
        ax.text(508, y[-1] + nudge, method, va="center", fontsize=13)
        if method == "Points score":
            ax.fill_between(
                part["checks"], part["low"], part["high"], color=OCEAN, alpha=0.13, lw=0
            )
    ax.set(xlim=(0, 503), ylim=(0, 128))
    ax.set_xlabel("Suppliers checked, out of 1,000")
    ax.set_ylabel("Later closures found")
    ax.grid(axis="x", visible=False)
    at = t[t["checks"] == 100].set_index("method")["closures_found"]
    finish(
        fig,
        "08_checks_and_finds",
        f"100 checks find {at['Points score']:.0f} later closures instead of {at['Random']:.0f}",
        f"Average of 2,000 lists with 1,000 companies each. {t['closures_in_list'].iloc[0]:.0f} of them "
        "closed by 2026. The shaded area holds 90% of the lists.",
    )


if __name__ == "__main__":
    for chart in (
        the_test,
        supplier_dots,
        accounts_and_closure,
        warning_signs,
        clean_up,
        score_points,
        unseen_years,
        finding_curve,
    ):
        chart()
        print(chart.__name__, "saved")
