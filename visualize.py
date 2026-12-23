"""Rebuild publication figures from existing results: python visualize.py [maps|charts|summary]."""
import os
import json
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / "outputs/.mpl"))
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import ListedColormap, PowerNorm
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.warp import transform_geom
from analysis import ROOT, STATS, MAPS, YEARS, NAMES, CRS, OUT, class_lookup

FIG = ROOT / "outputs/figures"
INK, MUTED = "#132E40", "#476075"
COLORS = ["#40916C", "#C15431", "#397DB7", "#174C3C", "#D9BC88", "#A5AAB0"]
LABELS = ["Tarım", "Yapılaşma", "Su", "Doğal bitki örtüsü", "Çıplak arazi", "Diğer"]
CHANGE = ["#CDD9D2", "#C32F16", "#E7AC52", "#20836B", "#7742A0", "#777F89", "#558BB3", "#EDEBE4"]
TYPES = ["Tarım korundu", "Tarım → yapılaşma", "Tarım → diğer sınıflar", "Yeni tarım",
         "Tarım dışı → yeni yapılaşma", "Yapılaşma korundu", "Diğer değişimler", "Diğer sabit alanlar"]
SOURCE = "Kaynak: GLC_FCS30D  •  30 m     /     Sınır: Bennett vd. (2026)     /     Lambert Azimutal Eş Alan"
mpl.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.spines.bottom": False,
                     "xtick.major.size": 0, "ytick.major.size": 0, "svg.hashsalt": "NileDelta"})


def tr(n, digits=2):
    return f"{n:,.{digits}f}".translate(str.maketrans(".,", ",."))


def page(title, sub, size=(11, 7)):
    fig = plt.figure(figsize=size)
    fig.text(.045, .926, title, weight="bold", size=20)
    fig.text(.045, .874, sub, size=11, color=MUTED)
    fig.text(.045, .031, SOURCE, color=MUTED, size=9)
    return fig


def save(fig, folder, name):
    dest = FIG / folder
    dest.mkdir(exist_ok=True, parents=True)
    fig.savefig(dest / f"{name}.png", dpi=300)
    if folder == "charts":
        fig.savefig(dest / f"{name}.svg", metadata={"Date": None})
    plt.close(fig)


def legend(ax, colors=COLORS, labels=LABELS, **kwargs):
    ax.legend(handles=[Patch(facecolor=c, label=l) for c, l in zip(colors, labels)],
              frameon=False, handlelength=1.3, labelspacing=1.1, **kwargs)


def boundary():
    geom = json.loads((ROOT/"nile_delta.geojson").read_text())["geometry"]
    return [p[0] for p in transform_geom("EPSG:4326", CRS, geom)["coordinates"]]


def frame(ax, bounds, small=False):
    ax.add_collection(LineCollection(boundary(), colors=INK, linewidths=.36))
    ax.set(xlim=(bounds.left, bounds.right), ylim=(bounds.bottom, bounds.top), aspect="equal")
    ax.set_axis_off()
    x, y = bounds.left+6000, bounds.bottom+9000
    ax.plot([x, x+50000], [y, y], color=INK, marker="|", lw=1.6)
    ax.text(x+25000, y+4200, "50 km", ha="center", size=9 if small else 11)
    ax.annotate("K", (.943,.92), xytext=(.943,.82), xycoords="axes fraction",
                ha="center", weight="bold", arrowprops=dict(arrowstyle="-|>", color=INK))


def draw_map(ax, year=None, small=False):
    path = MAPS/"change_1985_2022.tif" if not year else OUT/f"nile_delta_{year}.tif"
    with rio.open(path) as ds:
        b = ds.bounds
        shape = (ds.height//3, ds.width//3) if small else (ds.height//2, ds.width//2)
        image = ds.read(1, out_shape=shape)
    if year:
        image = class_lookup()[image]
        with rio.open(MAPS/"change_1985_2022.tif") as mask:
            image[mask.read(1, out_shape=shape) == 0] = 0
    colors = COLORS if year else CHANGE
    ax.imshow(image, extent=(b.left,b.right,b.bottom,b.top), interpolation="nearest",
              cmap=ListedColormap(["none"]+colors), vmin=0, vmax=len(colors))
    frame(ax, b, small)
    if small:
        ax.text(.01,.93,str(year),transform=ax.transAxes,weight="bold",size=15)


def maps():
    for year in YEARS+[None]:
        title = f"Nil Deltası’nda arazi örtüsü  ·  {year}" if year else "Nil Deltası’nda arazi dönüşümü  ·  1985–2022"
        sub = "Beş gözlem yılında ortak geçerli alan" if year else "Kırmızı alanlar 1985’te tarım, 2022’de geçirimsiz yüzey olarak sınıflandırıldı."
        fig = page(title, sub, (12, 8))
        draw_map(fig.add_axes([.04,.085,.66,.75]), year)
        key = fig.add_axes([.71,.13,.28,.64])
        key.axis("off")
        legend(key, COLORS if year else CHANGE, LABELS if year else TYPES, loc="center left", fontsize=11)
        save(fig, "maps", f"cover_{year}" if year else "change_1985_2022")
    fig = page("Nil Deltası’nda arazi örtüsü  ·  1985–2022", "Beş gözlem yılı  /  Ortak ölçek ve sınıflandırma", (17,10))
    for i in range(6):
        ax = fig.add_axes([.035+.315*(i%3), .468-.402*(i//3), .302,.389])
        if i < 5:
            draw_map(ax, YEARS[i], True)
        else:
            ax.axis("off")
            legend(ax, loc="center", fontsize=14)
    save(fig,"maps","comparison")
    density_map()


def density_map():
    features = json.loads((STATS/"grid_5km.geojson").read_text())["features"]
    polygons = [transform_geom("EPSG:4326", CRS, f["geometry"])["coordinates"][0] for f in features]
    values = [f["properties"]["converted_km2"] for f in features]
    fig = page("Tarımdan yapılaşmaya dönüşüm  ·  1985–2022",
               "5 × 5 km hücrelerde dönüşen alan (km²)   /   Numaralar en yüksek on değerin sırasını gösterir.", (13,8))
    ax = fig.add_axes([.035,.092,.625,.74])
    zoom = fig.add_axes([.69,.33,.26,.47])
    norm = PowerNorm(.5, 0, max(values))
    for panel in [ax, zoom]:
        collection = PolyCollection(polygons, array=np.array(values), cmap="YlOrRd", norm=norm,
                                    edgecolors="white", linewidths=.24)
        panel.add_collection(collection)
        panel.set_aspect("equal")
        for f in features[:10]:
            p = f["properties"]
            x, y, rank = p["x_m"], p["y_m"], p["rank"]
            if panel is ax and y < -70000:
                continue
            if panel is zoom and y >= -70000:
                continue
            panel.text(x, y, str(rank), ha="center", va="center", weight="bold", color="white",
                       bbox=dict(boxstyle="circle,pad=.23", fc=INK, ec="white", lw=.7))
    with rio.open(MAPS/"change_1985_2022.tif") as ds:
        frame(ax, ds.bounds)
    box = (4000, -112000, 38000, 34000)
    ax.add_patch(plt.Rectangle(box[:2], *box[2:], fill=False, ec=INK, lw=1.2))
    zoom.set(xlim=(4000,42000), ylim=(-112000,-78000), xticks=[], yticks=[])
    zoom.set_title("Güney kesimi  /  Ayrıntı", color=INK, pad=10)
    bar = fig.colorbar(collection, cax=fig.add_axes([.69,.235,.26,.022]), orientation="horizontal",
                       ticks=[0,1,3,6,10,max(values)], format=FuncFormatter(lambda n,i: tr(n,1)))
    bar.set_label("Dönüşen alan (km²)  ·  Karekök ölçeği", labelpad=9)
    save(fig,"maps","density_5km")

if __name__ == "__main__":
    maps()
