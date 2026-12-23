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


def axes(fig, rect=(.115,.16,.83,.61), horizontal=False):
    ax = fig.add_axes(rect)
    ax.set_axisbelow(True)
    ax.tick_params(pad=8, labelsize=11)
    ax.grid(axis="x" if horizontal else "y", color="#DFE7EB")
    axis = ax.xaxis if horizontal else ax.yaxis
    axis.set_major_formatter(FuncFormatter(lambda x,i: tr(x,0)))
    return ax


def annual(column):
    data = pd.read_csv(STATS/"land_cover_statistics.csv")
    return data.pivot(index="year", columns="category", values=column).loc[YEARS, NAMES]


def trends():
    areas = annual("area_km2")
    for i, (title, file) in enumerate([("Tarım alanlarının değişimi","agriculture"),
                                       ("Yapılaşmış alanların değişimi","built")]):
        fig = page(title+"  ·  1985–2022", "Nil Deltası   /   Alan (km²)   /   Noktalar gözlem yıllarını gösterir.")
        ax = axes(fig)
        y = areas.iloc[:, i]
        ax.plot(YEARS, y, color=COLORS[i], marker="os"[i], lw=3, ms=9)
        ax.set_xticks(YEARS)
        ax.set_xlim(1982,2025)
        ax.set_ylim(0 if i else np.floor(y.min()/1000)*1000, y.max()+.25*np.ptp(y))
        for x, v in y.items():
            ax.annotate(tr(v), (x,v), xytext=(0, -21 if (x == 1985 or x == 2005 and i == 0 or x == 1995 and i == 1) else 13),textcoords="offset points",ha="center",weight="bold")
        save(fig,"charts",file)
    fig = page("Arazi örtüsünün dağılımı", "Ortak analiz alanındaki pay (%)   /   Her sütun bir gözlem yılını gösterir.")
    ax = axes(fig,(.09,.16,.64,.63))
    base = np.zeros(len(YEARS))
    for i, (_, values) in enumerate(annual("percent_common_area").items()):
        ax.bar(YEARS, values, bottom=base, width=5, color=COLORS[i], edgecolor="white")
        for x, lo, v in zip(YEARS,base,values):
            ax.text(x,lo+v/2,tr(v,1),color="white" if i<4 else INK,ha="center",va="center",size=9)
        base += values.to_numpy()
    ax.set(xticks=YEARS,ylim=(0,100))
    legend(ax,loc="center left",bbox_to_anchor=(1.01,.5),fontsize=11)
    save(fig,"charts","composition")


def period_charts():
    periods = pd.read_csv(STATS/"change_statistics.csv").iloc[:4]
    x = (periods.start+periods.end)/2
    labels = [f"{a}–{b}" for a,b in zip(periods.start,periods.end)]
    fig = page("Tarım alanı kazanımları ve kayıpları", "Dönem toplamı (km²)   /   Kayıplar sıfır çizgisinin altında gösterilmiştir.")
    ax = axes(fig)
    for sign, color, col in [(1,COLORS[0],"agriculture_gain_km2"),(-1,COLORS[1],"agriculture_loss_km2")]:
        bars = ax.bar(x,sign*periods[col],width=5,color=color)
        ax.bar_label(bars,labels=[tr(sign*v) for v in periods[col]],padding=5)
    ax.set_xticks(x,labels)
    ax.margins(y=.16)
    ax.axhline(0,color=INK,lw=1)
    legend(ax,COLORS[:2],["Kazanım","Kayıp"],loc="lower right",ncol=2,bbox_to_anchor=(1,1))
    save(fig,"charts","gains_losses")
    fig = page("Tarımdan yapılaşmaya yıllık ortalama dönüşüm", "Dönemde dönüşen alanın yıl sayısına oranı (km²/yıl)")
    ax = axes(fig)
    bars = ax.bar(x, periods.conversion_km2_per_year, width=5, color=COLORS[1])
    ax.bar_label(bars,labels=[tr(v) for v in periods.conversion_km2_per_year],padding=6,weight="bold")
    ax.set_xticks(x,labels)
    ax.margins(y=.15)
    save(fig,"charts","conversion_rate")


def heatmap(unit):
    data = pd.read_csv(STATS/f"transition_1985_2022_{unit}.csv",index_col=0).loc[NAMES,NAMES]
    pct = unit == "row_percent"
    title = "Arazi örtüsü geçişleri: satır payı (%)" if pct else "Arazi örtüsü geçişleri (km²)"
    fig = page(title+"  ·  1985–2022","Satır: 1985 sınıfı    /    Sütun: 2022 sınıfı    /    Köşegen: aynı sınıfta kalan alan", (12,8))
    ax = fig.add_axes([.205,.13,.65,.62])
    norm = PowerNorm(.5 if pct else .3, vmin=0, vmax=100 if pct else data.values.max())
    im = ax.imshow(data, cmap="BuGn",norm=norm,aspect="auto")
    ax.set_xticks(range(6),LABELS,fontsize=10)
    ax.set_yticks(range(6),LABELS,fontsize=11)
    ax.xaxis.tick_top()
    ax.tick_params(pad=10)
    for (i,j),v in np.ndenumerate(data.values):
        label = "<0,01" if 0 < v < .005 else tr(v)
        ax.text(j,i,label,ha="center",va="center",color="white" if norm(v)>.65 else INK,weight="bold")
    ticks = [0,5,20,50,100] if pct else [0,100,1000,5000,10000, data.values.max()]
    cb = fig.colorbar(im,cax=fig.add_axes([.88,.13,.015,.62]),ticks=ticks,
                      format=FuncFormatter(lambda v,i: tr(v,0)))
    cb.outline.set_visible(False)
    fig.text(.205,.085,"Renk yoğunluğu doğrusal değildir. Hücrelerde gerçek değerler yazılıdır.",size=9,color=MUTED)
    save(fig,"charts","matrix_"+unit)


def charts():
    trends()
    period_charts()
    for unit in ["km2","row_percent"]:
        heatmap(unit)
    top = pd.read_csv(STATS/"top10_5km.csv")
    fig = page("Tarımdan yapılaşmaya dönüşümde ilk 10 hücre", "1985–2022   /   5 × 5 km hücrelerde dönüşen alan (km²)")
    ax = axes(fig,(.18,.14,.75,.67),True)
    bars = ax.barh(top["rank"],top.converted_km2,color=COLORS[1],height=.62)
    ax.set_yticks(top["rank"], [f"{i}.   {name}" for i,name in zip(top["rank"],top.cell_id)])
    ax.bar_label(bars, labels=[tr(v) for v in top.converted_km2],padding=6)
    ax.invert_yaxis()
    ax.margins(x=.13,y=.025)
    save(fig,"charts","ranking")


def signed_pct(value):
    return ("+" if value > 0 else "−" if value < 0 else "")+"%"+tr(abs(value))


def summary():
    changes = pd.read_csv(STATS/"change_statistics.csv")
    row = changes.query("start == 1985 and end == 2022").iloc[0]
    built = annual("area_km2").iloc[:,1]
    fig = page("Nil Deltası’nda kentsel büyüme ve tarım alanı değişimi",
               "1985–2022    /    Arazi örtüsü karşılaştırması    /    Yapılaşma göstergesi: geçirimsiz yüzeyler", (16,9))
    for i, year in enumerate([1985,2022]):
        draw_map(fig.add_axes([.035+i*.33,.305,.315,.49]),year,True)
    key = fig.add_axes([.04,.19,.64,.1])
    key.axis("off")
    legend(key, loc="center", ncol=3, fontsize=12, columnspacing=3)
    fig.text(.045,.115,"Yeni tarım alanları, kaybedilen tarım alanlarından daha genişti.",
             size=13,weight="bold",color=COLORS[3])
    fig.text(.045,.075,f"Yeni tarım alanı: {tr(row.agriculture_gain_km2)} km²     /     Tarım alanı kaybı: {tr(row.agriculture_loss_km2)} km²",
             size=11,color=MUTED)
    metrics = [("Yapılaşmış alan değişimi",signed_pct(row.built_pct),COLORS[1]),
               ("Tarım alanında net değişim",signed_pct(row.agriculture_pct),COLORS[3]),
               ("Tarımdan yapılaşmaya dönüşüm",tr(row.agriculture_to_built_km2)+" km²",INK)]
    for i,(title,value,color) in enumerate(metrics):
        y = .79-.14*i
        fig.text(.716,y,title,size=12,color=MUTED)
        fig.text(.716,y-.065,value,weight="bold",size=24,color=color)
    fig.text(.716,.35,"Yapılaşmış alan (km²)",size=12,weight="bold")
    ax = axes(fig,(.757,.13,.202,.19))
    ax.plot(YEARS,built,"s-",color=COLORS[1],lw=2.6)
    ax.set(xticks=YEARS,ylim=(0,built.max()*1.15))
    ax.tick_params(labelsize=9)
    save(fig,"summary","nile_delta_1985_2022")

if __name__ == "__main__":
    for task in sys.argv[1:] or ["maps", "charts", "summary"]:
        {"maps": maps, "charts": charts, "summary": summary}[task]()

