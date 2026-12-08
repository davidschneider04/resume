# CLAUDE.md

**No em-dashes (U+2014) and no en-dashes (U+2013), anywhere in the
repository.** Write `--` and `-` instead, including date ranges in
`resume.toml` ("Sep 2022 - Present").

Check with:

```sh
git ls-files -z | xargs -0 grep -nIP '\x{2014}|\x{2013}'
```

`resume.toml` is the source; the `.docx`, `.pdf` and `.svg` are build output,
committed because `.github/workflows/sync-site.yml` copies the `.pdf` and
`.docx` to davidtschneider.com from master. Run `uv run build.py` after every
content change and commit the outputs with it.
