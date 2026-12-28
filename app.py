import shutil

import streamlit as st
from rasterio.errors import RasterioIOError
from dashboard.data import ROOT, STATS, YEARS, atlas

WEB = ROOT / "dashboard"


def main():
    st.set_page_config(page_title="NileDelta · Arazi Değişim Analizi", layout="wide",
                       initial_sidebar_state="collapsed")
    st.html("""<style>header[data-testid=stHeader],#MainMenu,footer{display:none}
    .stMainBlockContainer{padding:0!important;max-width:none!important}
    .stMainBlockContainer iframe{position:fixed;inset:0;border:0;width:100%;height:100dvh!important}
    </style>""")
    csv = ["land_cover_statistics", "change_statistics", "grid_5km", "top10_5km",
           "transition_1985_2022_km2", "transition_1985_2022_row_percent"]
    files = [ROOT/"nile_delta.geojson", STATS/"grid_5km.geojson",
             *(STATS/f"{name}.csv" for name in csv),
             *(ROOT/f"data/processed/nile_delta_{y}.tif" for y in YEARS)]
    raw = ROOT/"data/raw"
    for tile in ("E25N35", "E30N35", "E30N30"):
        files.append(next(raw.glob(f"*_20002022_{tile}_*.tif"), raw/f"{tile}_20002022.tif"))
    try:
        with st.spinner("Nil Deltası harita katmanları hazırlanıyor…"):
            missing = [str(f.relative_to(ROOT)) for f in files if not f.is_file()]
            if missing:
                raise FileNotFoundError(", ".join(missing))
            sources = [WEB/"data.py", ROOT/"analysis.py", ROOT/"preprocess.py", ROOT/"previews.py"]
            data = atlas(tuple((f.name, f.stat().st_mtime_ns) for f in files + sources))
    except (OSError, RasterioIOError, ValueError, KeyError) as error:
        st.title("NileDelta · Veri hazırlığı")
        st.error("Veriler eksik veya okunamıyor. Büyük rasterlar GitHub deposuna dahil değildir.")
        if not files[0].exists():
            st.warning("Önce nile_delta.geojson dosyasını proje köküne geri yükleyin.")
        st.write("Sanal ortamda proje klasöründen şu komutları sırayla çalıştırıp sayfayı yenileyin.")
        st.code("python download.py\npython preprocess.py\npython analysis.py")
        with st.expander("Dosya bilgisi"):
            st.text(str(error))
        return
    # Serve the same lazy preview files as Pages, outside the iframe payload.
    assets = ROOT/"static/pressure"
    assets.mkdir(parents=True, exist_ok=True)
    for source in (ROOT/"docs/assets/pressure").glob("*"):
        target = assets/source.name
        if not target.exists() or source.stat().st_mtime_ns != target.stat().st_mtime_ns:
            shutil.copy2(source, target)
    shutil.copy2(ROOT/"docs/assets/governorates.json", assets.parent/"governorates.json")
    css = (WEB/"style.css").read_text(encoding="utf-8-sig")
    scripts = "\n".join(p.read_text(encoding="utf-8-sig") for p in sorted(WEB.glob("*.js")))
    st.iframe(f"""<!doctype html><html lang="tr"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>{css}</style><body><aside></aside><main></main>
    <script>const D={data};D.pressurePath="app/static/pressure/";{scripts}\nshow(0);</script></body></html>""",
              height=700, alt="Nil Deltası arazi değişim analizi")


if __name__ == "__main__":
    main()
