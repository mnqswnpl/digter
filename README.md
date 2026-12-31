# Digter

A growing collection of Afrikaans poems. The site is plain HTML, built by one Python script with nothing to install.

## Add a poem

1. Copy a file in `gedigte/` and name it `YYYY-MM-DD-short-name.md`.
2. Fill in the header. The poem goes live on its `datum`, just after midnight in South Africa.
3. Put its drawings in `tekeninge/` and its Instagram cover in `beelde/`.

| Header | What it means |
|---|---|
| `titel`, `digter`, `datum` | Required |
| `regte` | `publieke domein` or `toestemming` |
| `oorlede` | Year the poet died. Required for `publieke domein`, unless `digter` is `Anoniem` |
| `toestemming` | Who gave permission, and when. Required for `regte: toestemming` |
| `soort` | Shown instead of the poet's name, such as "Anonieme volkspoësie" |
| `bron`, `kort`, `beeld` | Source book (title between `*stars*` for italics), one-line description, cover image |

The build stops if the rights are unclear, or if the poet died too recently for the 70-year rule. It cannot check who translated or edited a text, or poems first published after the poet's death, so check those yourself.

This repository is public: anyone can read files for future dates too.

## Preview

    python3 bou.py --datum 2027-01-05
    python3 -m http.server -d _site

## Publish

In the repository's Settings > Pages, set Source to **GitHub Actions**. Every push to `main` then updates the site. The custom domain is set on the same page.

The typeface is Vollkorn, under the SIL Open Font License (`fonts/LICENSE`).
