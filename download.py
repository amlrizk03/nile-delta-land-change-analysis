import io
import time
import shutil
import zipfile
from pathlib import Path

import rasterio
import requests

DATA = Path(__file__).resolve().parent / "data" / "raw"


class RemoteArchive(io.RawIOBase):
    """Read ZIP metadata and requested members via bounded HTTP ranges."""

    def __init__(self, tile):
        self.url = f"https://zenodo.org/records/15063683/files/GLC_FCS30D_19852022maps_{tile}.zip"
        self.session = requests.Session()
        self.pos = 0
        self.cache = b""
        self.start = 0
        self.fetch("-65536")

    def fetch(self, span):
        for attempt in range(3):
            try:
                return self._fetch(span)
            except (requests.ConnectionError, requests.Timeout, requests.HTTPError):
                if attempt == 2:
                    raise
                time.sleep(2**attempt)

    def _fetch(self, span):
        headers = {"Range": "bytes=" + span, "Accept-Encoding": "identity"}
        with self.session.get(self.url, headers=headers, stream=True, timeout=90) as r:
            if r.status_code in (429, 500, 502, 503, 504):
                r.raise_for_status()
            if r.status_code != 206:
                raise IOError(f"Range request failed: HTTP {r.status_code}")
            interval, size = r.headers["Content-Range"].split("/")
            start, end = map(int, interval.removeprefix("bytes ").split("-"))
            if span != f"{start}-{end}" and span != f"-{int(size)-start}":
                raise IOError("Unexpected byte range")
            block = r.raw.read(end - start + 1)
            if len(block) != end - start + 1:
                raise IOError("Incomplete range")
            self.start, self.size, self.cache = start, int(size), block

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + offset
        return self.pos

    def read(self, n=-1):
        end = self.size if n < 0 else min(self.size, self.pos + n)
        if end <= self.pos:
            return b""
        if end - self.pos > 16 * 1024**2:
            raise IOError("Range too large")
        if not self.start <= self.pos <= end <= self.start + len(self.cache):
            self.fetch(f"{self.pos}-{end-1}")
        result = self.cache[self.pos-self.start:end-self.start]
        self.pos = end
        return result

    def close(self):
        self.session.close()
        super().close()


def download(archive, tile, periods):
    # A complete local copy must also work without network access.
    pending = []
    for period in periods:
        path = next(DATA.glob(f"*_{period}_{tile}_*.tif"), None)
        if path is None:
            pending.append(period)
        else:
            with rasterio.open(path) as ds:
                if ds.count != (3 if period == "19852000" else 23) or ds.crs.to_epsg() != 4326:
                    raise ValueError(f"Geçersiz kaynak raster: {path.name}")
    if not pending:
        return
    with RemoteArchive(archive) as remote, zipfile.ZipFile(remote) as z:
        for period in pending:
            member, = [m for m in z.namelist() if f"_{period}_{tile}_" in m and m.endswith(".tif")]
            path = DATA / Path(member).name
            if not path.exists():
                print(path.name, z.getinfo(member).compress_size, flush=True)
                tmp = path.with_suffix(".part")
                with z.open(member) as src, tmp.open("wb") as dst:
                    shutil.copyfileobj(src, dst, 8 * 1024**2)
                tmp.rename(path)
            with rasterio.open(path) as ds:
                print(path.name, ds.bounds, ds.crs, ds.shape, ds.count, ds.res, flush=True)
                ds.read(window=rasterio.windows.Window(ds.width // 2, ds.height // 2, 64, 64))


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    periods = ["19852000", "20002022"]
    download("E20-E25", "E25N35", periods)
    download("E30-E35", "E30N35", periods)

    download("E30-E35", "E30N30", periods)
