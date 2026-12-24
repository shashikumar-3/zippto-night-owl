from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip"
DEST = Path(__file__).resolve().parents[1] / "data" / "raw" / "zippto_night_owl_v1.1.zip"


def main() -> None:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    request = Request(URL, headers={"User-Agent": "zippto-night-owl-reproducible-download/1.0"})
    try:
        with urlopen(request, timeout=60) as response, DEST.open("wb") as target:
            while chunk := response.read(1024 * 1024):
                target.write(chunk)
    except Exception:
        DEST.unlink(missing_ok=True)
        raise
    print(f"Downloaded {DEST} ({DEST.stat().st_size:,} bytes). Validate the archive before extraction.")


if __name__ == "__main__":
    main()
