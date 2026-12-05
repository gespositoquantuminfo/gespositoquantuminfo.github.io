#!/usr/bin/env python3
"""Convert publication figures from PDF to the PNG paths used by index.html."""

from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources/publications"
OUTPUT = ROOT / "images/publications"


class ThumbnailParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.names = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img" and "publication-thumbnail" in attrs.get("class", "").split():
            self.names.add(Path(attrs["src"]).stem)


def main():
    pdfs = sorted(path for path in SOURCE.iterdir() if path.suffix.lower() == ".pdf")
    if not pdfs:
        print(f"Nessun PDF da convertire. Carica le figure in {SOURCE}")
        return 0
    if not shutil.which("pdftoppm"):
        print("Manca pdftoppm: installa Poppler (su Ubuntu: sudo apt install poppler-utils).", file=sys.stderr)
        return 1

    parser = ThumbnailParser()
    parser.feed((ROOT / "index.html").read_text())
    unknown = [path.name for path in pdfs if path.stem not in parser.names]
    if unknown:
        print("Nomi non associati alle pubblicazioni: " + ", ".join(unknown), file=sys.stderr)
        print("Usa i nomi elencati nel README, con estensione .pdf.", file=sys.stderr)
        return 1

    OUTPUT.mkdir(parents=True, exist_ok=True)
    failed = False
    for pdf in pdfs:
        # Replace the existing thumbnail only after successful conversion.
        with tempfile.TemporaryDirectory(prefix="pdf-thumbnail-", dir=OUTPUT) as temporary:
            prefix = Path(temporary) / "thumbnail"
            result = subprocess.run(
                ["pdftoppm", "-f", "1", "-singlefile", "-scale-to", "600", "-png", str(pdf), str(prefix)],
                capture_output=True, text=True,
            )
            if result.returncode:
                print(f"Errore nella conversione di {pdf.name}: {result.stderr.strip()}", file=sys.stderr)
                failed = True
                continue
            destination = OUTPUT / (pdf.stem + ".png")
            prefix.with_suffix(".png").replace(destination)
            print(f"{pdf.name} → {destination.relative_to(ROOT)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
