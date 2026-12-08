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

## Publishing

The resume on davidtschneider.com updates through a pull request, not
directly. When a push to `master` changes the `.pdf` or `.docx`,
`.github/workflows/sync-site.yml` copies both into the site repository,
re-renders the site's preview image from the PDF, and opens a pull request
there from the branch `resume-update` (or updates the one already open).
Merging it deploys the site.

The workflow refuses to run while `resume.toml` has `<MISSING>`
placeholders. It can also be started by hand from the Actions tab.

It needs one secret, `SITE_TOKEN`: a fine-grained personal access token
whose repository access is only `davidtschneiderdotcom`, with Contents and
Pull requests set to read and write. When the token expires the workflow
fails at its second checkout; make a new one and replace the secret:

```sh
gh secret set SITE_TOKEN --repo davidschneider04/resume
```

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
