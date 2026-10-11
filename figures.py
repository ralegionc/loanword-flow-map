"""The five figures. Reads out/ from flows.py and writes figures/.

fig1_map.png          each language's main lender, three eras
fig2_succession.png   how much of a typical language's borrowing each donor supplied
fig3_reversals.png    the direction index D for the pairs that swapped, and one that did not
fig4_biography.png    where four languages got their loans, century by century
fig5_sensitivity.png  which pairs reverse under which of sensitivity.py's variants
"""
import argparse
import os

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.patheffects as pe_
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch

import languages as L

SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, BASE, OTHER = "#e1e0d9", "#c3c2b7", "#b5b3ab"
ERAS = ["before 1100", "1100-1500", "after 1500"]

# donor groups, in fixed slot order; anything else is Other
GROUPS = [("English", "#2a78d6", {"English"}),
          ("French", "#eb6834", {"French"}),
          ("Latin", "#1baf7a", {"Latin"}),
          ("Arabic and Persian", "#eda100", {"Arabic", "Persian"}),
          ("Greek", "#e87ba4", {"Greek"}),
          ("Germanic", "#008300", {"German", "Low German", "Dutch", "Old Norse", "Frankish",
                                   "Danish", "Swedish", "Norwegian", "Gothic", "Frisian",
                                   "Icelandic"}),
          ("Sanskrit and Pali", "#4a3aa7", {"Sanskrit", "Pali", "Prakrit"}),
          ("Chinese", "#e34948", {"Chinese"})]
COLOR = {name: c for name, c, _ in GROUPS}
COLOR["Other"] = OTHER


def group(lin):
    for name, _, members in GROUPS:
        if lin in members:
            return name
    return "Other"


plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10,
    "axes.edgecolor": BASE, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.linewidth": 0.8,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
})


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


EXTENT = (-22, 148, -14, 71)            # lon, lon, lat, lat: Europe to Japan
# label nudges (points) where donors sit on top of each other in Europe
NUDGE = {"English": (-46, 5), "French": (-43, -11), "Frankish": (6, 5), "Latin": (7, -10),
         "Greek": (-36, -13), "German": (7, -4), "Low German": (7, 4), "Dutch": (-33, 6),
         "Danish": (-39, 1), "Swedish": (6, 3), "Polish": (6, -1), "Old Norse": (6, 4),
         "Akkadian": (-54, 0), "Sumerian": (7, -11), "Aramaic": (-48, 5), "Spanish": (-44, -9),
         "Pali": (6, -11), "Prakrit": (-41, -4), "Russian": (6, 2), "Turkish": (-34, 7)}


def on_map(lin):
    lat, lon = L.COORDS[lin]
    return EXTENT[0] <= lon <= EXTENT[1] and EXTENT[2] <= lat <= EXTENT[3]


def fig_map(tag):
    pe = pd.read_csv("out/pairs_era{}.csv".format(tag))
    pe = pe[pe.recv_total >= 30]
    proj = ccrs.Robinson(central_longitude=60)
    fig, axes = plt.subplots(3, 1, figsize=(9.6, 16), subplot_kw=dict(projection=proj))
    missing, off = set(), []
    halo = [pe_.withStroke(linewidth=2.6, foreground=SURFACE)]
    for ax, era in zip(axes, ERAS):
        ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
        ax.coastlines(resolution="50m", color=BASE, lw=0.5)
        ax.add_feature(cfeature.BORDERS.with_scale("50m"), edgecolor=GRID, lw=0.4)
        ax.spines["geo"].set_edgecolor(GRID)
        e = pe[pe.era == era].sort_values("w", ascending=False)
        top = e.groupby("recv_lin").head(2)
        top = top[(top.groupby("recv_lin").cumcount() == 0) | (top.share >= 0.25)]
        donors = {}
        for row in top.sort_values("share").itertuples():
            ends = (row.donor_lin, row.recv_lin)
            if any(x not in L.COORDS for x in ends):
                missing |= {x for x in ends if x not in L.COORDS}
                continue
            if not all(on_map(x) for x in ends):
                off.append("{} to {} ({})".format(row.donor_lin, row.recv_lin, era))
                continue
            (la1, lo1), (la2, lo2) = L.COORDS[row.donor_lin], L.COORDS[row.recv_lin]
            p1 = proj.transform_point(lo1, la1, ccrs.PlateCarree())
            p2 = proj.transform_point(lo2, la2, ccrs.PlateCarree())
            ax.add_patch(FancyArrowPatch(p1, p2, connectionstyle="arc3,rad=0.18",
                                         arrowstyle="-|>,head_length=4,head_width=2.2",
                                         lw=0.5 + 3.5 * row.share,
                                         color=COLOR[group(row.donor_lin)], alpha=0.85,
                                         shrinkA=4, shrinkB=3, zorder=3))
            donors[row.donor_lin] = p1
            ax.plot(*p2, "o", ms=3.2, color=INK2, mec=SURFACE, mew=0.8, zorder=4)
        for lin, p in donors.items():
            ax.plot(*p, "o", ms=7.5, color=COLOR[group(lin)], mec=SURFACE, mew=1.5, zorder=5)
            ax.annotate(lin, p, xytext=NUDGE.get(lin, (6, 4)), textcoords="offset points",
                        fontsize=8.5, fontweight="bold", color=INK, zorder=6, path_effects=halo)
        ax.set_title("{}  ·  {} languages with at least 30 dated loans".format(
            era, e.recv_lin.nunique()), loc="left", fontsize=11, color=INK, pad=6)
    handles = [Line2D([], [], color=c, lw=3, label=name) for name, c, _ in GROUPS]
    handles.append(Line2D([], [], color=OTHER, lw=3, label="Other"))
    handles.append(Line2D([], [], marker="o", ls="", color=INK2, ms=4, label="receiving language"))
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 0.022))
    fig.suptitle("Each language's main lender, by era", x=0.04, ha="left", fontsize=15,
                 color=INK, y=0.993)
    fig.text(0.04, 0.972, "Arrows run from donor to receiver; width is the donor's share of the "
             "receiver's loans.\nA second donor is drawn when it supplied at least a quarter.",
             fontsize=9.5, color=INK2, va="top")
    if off:
        fig.text(0.04, 0.008, "Off the map: " + "; ".join(off) + ".", fontsize=8.5, color=MUTED)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.935, bottom=0.075, hspace=0.1)
    fig.savefig("figures/fig1_map{}.png".format(tag), dpi=160)
    plt.close(fig)
    if missing:
        print("no coordinates (not drawn): " + ", ".join(sorted(missing)))


def fig_succession(tag):
    s = pd.read_csv("out/succession{}.csv".format(tag))
    keep = (s.groupby("donor_lin").mean_share.max().sort_values(ascending=False).head(8).index)
    highlight = {"Greek": COLOR["Greek"], "Latin": COLOR["Latin"], "French": COLOR["French"],
                 "English": COLOR["English"]}
    fig, ax = plt.subplots(figsize=(8.5, 6))
    style(ax)
    x = np.arange(len(ERAS))
    ends = []
    for lin in keep[::-1]:
        g = s[s.donor_lin == lin].set_index("era").reindex(ERAS)
        c = highlight.get(lin, OTHER)
        lw = 2.4 if lin in highlight else 1.4
        y = g.mean_share.values * 100
        ax.plot(x, y, color=c, lw=lw, zorder=3 if lin in highlight else 2,
                solid_capstyle="round")
        ax.vlines(x, g.lo.values * 100, g.hi.values * 100, color=c, lw=lw, alpha=0.6)
        ax.plot(x, y, "o", ms=8 if lin in highlight else 6, color=c, mec=SURFACE, mew=2,
                zorder=4)
        ends.append((y[-1], lin, c))
    # direct labels at the right end, nudged apart
    ends.sort()
    placed = []
    for y, lin, c in ends:
        yy = y if not placed or y - placed[-1] > 0.9 else placed[-1] + 0.9
        placed.append(yy)
        ax.annotate(lin, (x[-1], y), xytext=(x[-1] + 0.08, yy), fontsize=9.5,
                    color=INK if c != OTHER else INK2, va="center",
                    fontweight="bold" if c != OTHER else "normal")
    ax.set_xticks(x)
    ax.set_xticklabels(ERAS, color=INK2)
    ax.set_xlim(-0.15, len(ERAS) - 0.55)
    ax.set_ylim(0, None)
    ax.set_ylabel("mean share of a language's loans (%)")
    n = s.groupby("era").receivers.first().reindex(ERAS).values
    for xi, ni in zip(x, n):
        ax.text(xi, -0.075, "{} languages".format(ni), transform=ax.get_xaxis_transform(),
                ha="center", fontsize=8.5, color=MUTED)
    ax.set_title("Who supplied the loans of a typical language", loc="left", fontsize=13,
                 color=INK, pad=22)
    ax.text(0, 1.02, "Every language with at least 30 dated loans in the era counts once. "
            "Whiskers are 95% bootstrap intervals.", transform=ax.transAxes, fontsize=9,
            color=INK2)
    fig.tight_layout()
    fig.savefig("figures/fig2_succession{}.png".format(tag), dpi=150)
    plt.close(fig)


REV_PANELS = [("Dutch", "English"), ("Czech", "Polish"), ("Dutch", "German"),
              ("Chinese", "Japanese"), ("English", "French")]


def fig_reversals(tag):
    d = pd.read_csv("out/direction{}.csv".format(tag))
    fig, axes = plt.subplots(1, len(REV_PANELS), figsize=(14, 4.4), sharey=True)
    for ax, (p, q) in zip(axes, REV_PANELS):
        a, b = sorted([p, q])
        g = d[(d.a == a) & (d.b == b)].set_index("era").reindex(ERAS)
        sign = 1 if a == p else -1                    # plot so that up means p lends more
        style(ax)
        ax.axhline(0, color=BASE, lw=1)
        for i, era in enumerate(ERAS):
            r = g.loc[era]
            if pd.isna(r.D):
                ax.text(i, 0.12, "too few\nloans", ha="center", fontsize=8, color=MUTED)
                continue
            y, lo, hi = sign * r.D, sign * r.D_lo, sign * r.D_hi
            sig = (r.D_lo > 0) or (r.D_hi < 0)
            ax.vlines(i, min(lo, hi), max(lo, hi), color=COLOR["English"], lw=2)
            ax.plot(i, y, "o", ms=8, color=COLOR["English"] if sig else SURFACE,
                    mec=COLOR["English"], mew=2, zorder=3)
        ax.set_xticks(range(len(ERAS)))
        ax.set_xticklabels(["before\n1100", "1100-\n1500", "after\n1500"], color=INK2)
        ax.set_xlim(-0.5, 2.5)
        ax.set_title("{} and {}".format(p, q), loc="left", fontsize=11, color=INK)
        ax.text(0.98, 0.97, "{} lends more".format(p), transform=ax.transAxes, fontsize=8.5,
                color=INK2, va="top", ha="right")
        ax.text(0.98, 0.03, "{} lends more".format(q), transform=ax.transAxes, fontsize=8.5,
                color=INK2, va="bottom", ha="right")
    ticks = [-2, -1, 0, 1, 2, 3]
    axes[0].set_yticks(ticks)
    axes[0].set_yticklabels(["100x", "10x", "even", "10x", "100x", "1000x"])
    axes[0].set_ylim(-2.4, 3.1)
    axes[0].set_ylabel("how much more one side lends\n(ratio of the two shares)")
    fig.suptitle("Three pairs whose direction of borrowing reversed, and two that only closed the gap",
                 x=0.01, ha="left", fontsize=13, color=INK)
    fig.text(0.01, 0.885, "Filled: 95% interval excludes an even exchange. Chinese and Japanese fall from "
             "about 400x to 1.3x, English and French from about 24x to 1.6x; neither crosses.", fontsize=9, color=INK2)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.78, bottom=0.16, wspace=0.12)
    fig.savefig("figures/fig3_reversals{}.png".format(tag), dpi=150)
    plt.close(fig)


BIO_PANELS = ["English", "Spanish", "Turkish", "Japanese"]


def fig_biography(tag):
    b = pd.read_csv("out/biography{}.csv".format(tag))
    b["grp"] = b.donor_lin.map(group)
    order = [name for name, _, _ in GROUPS] + ["Other"]
    fig, axes = plt.subplots(len(BIO_PANELS), 1, figsize=(9, 10.5), sharex=True)
    used = set()
    for ax, lin in zip(axes, BIO_PANELS):
        g = b[b.recv_lin == lin].groupby(["century", "grp"]).share.sum().unstack(fill_value=0)
        g = g.reindex(columns=[o for o in order if o in g.columns])
        tot = b[b.recv_lin == lin].groupby("century").total.first()
        g = g[tot.reindex(g.index) >= 15]             # centuries with almost no loans are noise
        # one bar per century, so a century with too few loans is a visible gap rather
        # than a line drawn across it
        bottom = np.zeros(len(g))
        for col in g.columns:
            ax.bar(g.index.values + 50, g[col].values * 100, width=92, bottom=bottom,
                   color=COLOR[col], edgecolor=SURFACE, lw=1)
            bottom += g[col].values * 100
        used |= set(g.columns)
        style(ax)
        ax.set_ylim(0, 100)
        ax.set_yticks([0, 50, 100])
        ax.set_yticklabels(["0", "50%", "100%"])
        ax.set_title(lin, loc="left", fontsize=11, color=INK)
        ax.set_xlim(500, 2000)
    axes[-1].set_xticks(range(500, 2001, 100))
    axes[-1].set_xticklabels([str(c) if c % 500 == 0 else "" for c in range(500, 2001, 100)])
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLOR[o]) for o in order if o in used]
    fig.legend(handles, [o for o in order if o in used], loc="lower center", ncol=5,
               frameon=False, fontsize=9)
    fig.suptitle("Where four languages got their loans, century by century", x=0.02,
                 ha="left", fontsize=13, color=INK)
    fig.text(0.02, 0.945, "Each loan is spread evenly over the years its stage allows, so the "
             "steps fall on stage boundaries (1150, 1500, 1928) rather than on events.\n"
             "Centuries with fewer than 15 dated loans are left blank.",
             fontsize=9, color=INK2, va="top")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.895, bottom=0.09, hspace=0.32)
    fig.savefig("figures/fig4_biography{}.png".format(tag), dpi=140)
    plt.close(fig)


def fig_sensitivity(tag):
    path = "out/sensitivity{}.csv".format(tag)
    if not os.path.exists(path):
        return
    sv = pd.read_csv(path)
    variants = list(dict.fromkeys(sv.variant))
    hit = sv[sv.reversal | sv.nominal]
    pairs = (sv[sv.reversal].groupby("pair").size()
             .reindex(hit.pair.unique(), fill_value=0).sort_values(ascending=False).index.tolist())
    fig, ax = plt.subplots(figsize=(2.6 + 1.0 * len(pairs), 0.42 * len(variants) + 1.9))
    for i, v in enumerate(variants):
        g = sv[sv.variant == v].set_index("pair")
        for j, p in enumerate(pairs):
            if p not in g.index:
                continue
            r = g.loc[p]
            if r.reversal:
                ax.plot(j, i, "o", ms=11, color=COLOR["English"], mec=SURFACE, mew=1.5)
            elif r.nominal:
                ax.plot(j, i, "o", ms=9, color=SURFACE, mec=COLOR["English"], mew=1.6)
        ax.axhline(i, color=GRID, lw=0.5, zorder=0)
    n_rev = sv[sv.reversal].groupby("pair").size()
    ax.set_xticks(range(len(pairs)))
    ax.set_xticklabels(["{}\n{} of {}".format(p.replace(" / ", " and\n"), int(n_rev.get(p, 0)),
                                             len(variants)) for p in pairs], fontsize=8.5,
                       color=INK2)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(variants)))
    ax.set_yticklabels(variants, fontsize=9, color=INK2)
    ax.set_ylim(len(variants) - 0.5, -0.5)
    ax.set_xlim(-0.6, len(pairs) - 0.4)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    fig.suptitle("Which pairs reverse under which choices", x=0.01, ha="left", fontsize=13,
                 color=INK)
    fig.text(0.01, 0.015, "Filled: a reversal after the Holm correction. Ring: a reversal by "
             "uncorrected 95% intervals only. Each row changes one choice from the baseline.",
             fontsize=8.5, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig("figures/fig5_sensitivity{}.png".format(tag), dpi=150)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    os.makedirs("figures", exist_ok=True)
    fig_map(args.tag)
    fig_succession(args.tag)
    fig_reversals(args.tag)
    fig_biography(args.tag)
    fig_sensitivity(args.tag)
    print("figures/fig1-5{}.png".format(args.tag))


if __name__ == "__main__":
    main()
