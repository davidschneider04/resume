# resume

David Schneider's resume, kept as text in `resume.toml` and built into three
formats:

| File | For |
|---|---|
| `DavidSchneiderResume.docx` | applications that want Word |
| `DavidSchneiderResume.pdf` | everything else |
| `DavidSchneiderResume.svg` | embedding as an image |

```sh
uv run build.py
```

The build prints how many `<MISSING>` placeholders are left in
`resume.toml`, and warns if the PDF runs past one page.

## Variants

A bullet or certification written as `{ text = "...", only = ["finops"] }`
in `resume.toml` is left out of the default build and included in that
variant:

```sh
uv run build.py --variant finops   # writes DavidSchneiderResume-finops.*
```

Variant outputs are not committed; the default build is the public one.

## How it works

`build.py` lays the page out once, as the `.docx`. LibreOffice converts that
file to PDF, and `pdftocairo` converts the PDF's page to SVG, so all three
show the same layout with the same line breaks. The font is Arial: on Linux,
LibreOffice substitutes Liberation Sans, which has the same character
widths, so a line that fits in the PDF also fits in Word.

## Requirements

- [uv](https://docs.astral.sh/uv/), which installs `python-docx` for the
  script on first run (declared at the top of `build.py`)
- LibreOffice (`soffice` or `libreoffice` on the PATH)
- poppler-utils, for `pdftocairo` and `pdfinfo`
