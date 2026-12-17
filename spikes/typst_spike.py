# M1-1 Typst compile spike (throwaway; not shipped template code, not src/).
# Compiles a trivial Typst document to spikes/out.pdf via the Python `typst`
# binding, then verifies with pypdf. Exits non-zero on any failure and removes
# the output PDF, so a partial/failed compile is never reported as a pass.
import platform
import sys
import tempfile
from pathlib import Path

import pypdf
import typst
from pypdf import PdfReader
from pypdf.errors import PyPdfError

MARKER = "FITCV-SPIKE-MARKER-001"
OUT = Path(__file__).parent / "out.pdf"

SOURCE = f"""\
#set page(paper: "a4", margin: 20mm)
#set text(font: "Libertinus Serif", size: 11pt)
= Fit-CV Compile Spike
Trivial document proving the typst wheel compiles on this box.
Marker: {MARKER}
Second line of ordinary text.
"""


def main() -> int:
    try:
        # The typst binding takes a .typ file path, not a source string
        # (a bare source string is treated as a filename and fails).
        with tempfile.TemporaryDirectory(dir=OUT.parent) as td:
            src = Path(td) / "input.typ"
            src.write_text(SOURCE, encoding="utf-8")
            typst.compile(str(src), output=str(OUT))
        reader = PdfReader(str(OUT))
        pages = len(reader.pages)
        text = "".join(page.extract_text() or "" for page in reader.pages)
        if pages != 1:
            raise AssertionError(f"expected 1 page, got {pages}")
        if MARKER not in text:
            raise AssertionError(f"marker {MARKER!r} not in extracted text")
        size = OUT.stat().st_size
    except (AssertionError, OSError, PyPdfError, typst.TypstError) as exc:
        # compile error, unreadable PDF, or failed check
        print(f"SPIKE FAIL: {exc!r}", file=sys.stderr)
        OUT.unlink(missing_ok=True)
        return 1
    print(f"typst_version={typst.__version__}")
    print(f"pypdf_version={pypdf.__version__}")
    print(f"python={sys.version.split()[0]}")
    print(f"platform={platform.platform()}")
    print(f"pages={pages}")
    print(f"pdf_bytes={size}")
    print(f"marker_found={MARKER in text}")
    print("SPIKE PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
