import streamlit as st
from dashboard.data import ROOT, STATS, atlas

WEB = ROOT / "dashboard"


def main():
    st.set_page_config(page_title="NileDelta · Arazi Değişim Analizi", layout="wide",
                       initial_sidebar_state="collapsed")
    st.html("""<style>header[data-testid=stHeader],#MainMenu,footer{display:none}
    .stMainBlockContainer{padding:0!important;max-width:none!important}
    .stMainBlockContainer iframe{position:fixed;inset:0;border:0;width:100%;height:100dvh!important}
    </style>""")
    files = [*STATS.glob("*.csv"), STATS/"grid_5km.geojson",
             *(ROOT/"data/processed").glob("*.tif"), *(ROOT/"data/raw").glob("*20002022*.tif")]
    with st.spinner("Nil Deltası harita katmanları hazırlanıyor…"):
        data = atlas(tuple((f.name, f.stat().st_mtime_ns) for f in files))
    css = (WEB/"style.css").read_text(encoding="utf-8-sig")
    scripts = "\n".join(p.read_text(encoding="utf-8-sig") for p in sorted(WEB.glob("*.js")))
    st.iframe(f"""<!doctype html><html lang="tr"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>{css}</style><body><aside></aside><main></main>
    <script>const D={data};{scripts}\nshow(0);</script></body></html>""",
              height=700, alt="Nil Deltası arazi değişim analizi")


if __name__ == "__main__":
    main()
