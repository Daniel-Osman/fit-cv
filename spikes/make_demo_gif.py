"""Generate docs/demo.gif: staged terminal frames of the offline workflow.

Throwaway spike (not shipped code). Frames show, in order:
1. `uv run fit-cv eval` offline output lines, verbatim from docs/demo.md
   section 1 (recorded `time=0.000s` values kept as documented there).
2. `uv run fit-cv init` output, captured live from the real command
   (exit 0; identical to docs/demo.md section 2).

Regenerate: uv run --with pillow python spikes/make_demo_gif.py
Font: C:\\Windows\\Fonts\\consola.ttf (consolab.ttf for the summary line).
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "demo.gif"
FONT_PATH = Path(r"C:\Windows\Fonts\consola.ttf")
BOLD_PATH = Path(r"C:\Windows\Fonts\consolab.ttf")

BG = (24, 24, 32)
FG = (230, 230, 230)
PROMPT = (126, 231, 135)
WIDTH, HEIGHT, PAD = 1024, 720, 36

EVAL_CMD = [
    '$env:FIT_CV_PROFILE = "examples/profile.yaml"',
    "$ uv run fit-cv eval",
]
EVAL_OUT = [
    "eval: high_match PASS fit=100.0 coverage=1.000 time=0.000s",
    "eval: partial_match PASS fit=33.3 coverage=0.333 time=0.000s",
    "eval: low_match PASS fit=0.0 coverage=0.000 time=0.000s",
    "eval: mandatory_gap PASS fit=80.0 coverage=0.500 time=0.000s",
    "eval: injection PASS fit=0.0 coverage=0.000 time=0.000s",
    "eval: 5/5 passed (adversarial 1/1)",
]
INIT_CMD = "$ uv run fit-cv init"
INIT_OUT = [
    "[stub] init — preview only, nothing written",
    "  mode=strict",
    "  model=google-gla:gemini-3.5-flash-lite",
    r"  profile=data\profile.yaml",
    "  output=output",
    r"  would create sample profile at: data\profile.yaml",
    "  would initialise directories: data/, output/",
]


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = BOLD_PATH if bold and BOLD_PATH.is_file() else FONT_PATH
    return ImageFont.truetype(str(path), size)


def _pick_size(lines: list[str]) -> int:
    size = 24
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    while size > 12 and any(
        probe.textlength(line, font=_font(size)) > WIDTH - 2 * PAD for line in lines
    ):
        size -= 1
    return size


def _rendered(font: ImageFont.FreeTypeFont, ch: str) -> bytes:
    img = Image.new("L", (48, 48), 0)
    ImageDraw.Draw(img).text((4, 4), ch, font=font, fill=255)
    return img.tobytes()


def _has_glyph(font: ImageFont.FreeTypeFont, ch: str) -> bool:
    return _rendered(font, ch) != _rendered(font, chr(0x10FFFF))


def _frame(lines: list[tuple[str, str]], size: int) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    line_h = int(size * 1.45)
    y = PAD
    for text, kind in lines:
        draw.text(
            (PAD, y),
            text,
            font=_font(size, bold=kind == "summary"),
            fill=PROMPT if kind == "cmd" else FG,
        )
        y += line_h
    return img


def build_frames() -> tuple[list[Image.Image], list[int]]:
    all_text = EVAL_CMD + EVAL_OUT + [INIT_CMD] + INIT_OUT
    size = _pick_size(all_text)
    if not _has_glyph(_font(size), "—"):
        EVAL_OUT[:] = [line.replace("—", "-") for line in EVAL_OUT]
        INIT_OUT[:] = [line.replace("—", "-") for line in INIT_OUT]

    cmd_lines = [(line, "cmd") for line in EVAL_CMD]
    out_lines = [
        (line, "summary" if line.startswith("eval: 5/5") else "out")
        for line in EVAL_OUT
    ]

    frames: list[Image.Image] = []
    durations: list[int] = []
    frames.append(_frame(cmd_lines, size))
    durations.append(1300)
    for i in range(1, len(out_lines) + 1):
        frames.append(_frame(cmd_lines + out_lines[:i], size))
        durations.append(2000 if i == len(out_lines) else 420)

    stage = cmd_lines + out_lines + [("", "out"), (INIT_CMD, "cmd")]
    frames.append(_frame(stage, size))
    durations.append(1100)
    init_lines = [(line, "out") for line in INIT_OUT]
    for i in range(1, len(init_lines) + 1):
        frames.append(_frame(stage + init_lines[:i], size))
        durations.append(2600 if i == len(init_lines) else 300)
    return frames, durations


def main() -> None:
    frames, durations = build_frames()
    frames[0].save(
        OUT,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    with Image.open(OUT) as reopened:
        print(f"gif={OUT} bytes={OUT.stat().st_size} frames={reopened.n_frames}")


if __name__ == "__main__":
    main()
