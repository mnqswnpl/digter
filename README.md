# Digter

A growing collection of Afrikaans poems. The site is plain HTML, built by one Python script with nothing to install.

## Add a poem

1. Copy a file in `gedigte/` and name it `YYYY-MM-DD-short-name.md`.
2. Fill in the header. The poem goes live on its `datum`, during the night, South African time.
3. Put its drawings in `tekeninge/` and its Instagram cover in `beelde/`.

| Header | What it means |
|---|---|
| `titel`, `digter`, `datum` | Required |
| `regte` | `publieke domein` or `toestemming` |
| `afdeling` | `bekend` (the default) or `nuwe stemme` for poems sent in by readers |
| `oorlede` | Year the poet died. Required for `publieke domein`, unless `digter` is `Anoniem` |
| `toestemming` | Who gave permission, and when. Required for `regte: toestemming` |
| `uitleg` | `gesentreer` centres the poem |
| `nagelaat` | `ja` for a poet who has died: the page then thanks the family for permission |
| `soort` | Shown instead of the poet's name, such as "Anonieme volkspoësie" |
| `bron`, `kort`, `beeld` | Source book (title between `*stars*` for italics), one-line description, cover image |

To indent a line of verse, put two spaces in front of it for each step.

The build stops if the rights are unclear, or if the poet died too recently for the 70-year rule. It cannot check who translated or edited a text, or poems first published after the poet's death, so check those yourself.

This repository is public: anyone can read files for future dates too.

## Poems sent in by readers

Put the link to the submission form in `VORM` at the top of `bou.py`. Until then, the site says that submissions open soon. The "Nuwe stemme" section shows once there is a form or a submitted poem.

For each poem you accept, use `afdeling: nuwe stemme`, `regte: toestemming` and, for example, `toestemming: form, 2027-01-05`. A `## Van die digter` section is optional. Never put an email address or a real name behind a pen name in these files, because the repository is public.

## Preview

    python3 bou.py --datum 2027-01-05
    python3 -m http.server -d _site

## Publish

In the repository's Settings > Pages, set Source to **GitHub Actions**. Every push to `main` then updates the site. The custom domain is set on the same page.

The typeface is Vollkorn, under the SIL Open Font License (`fonts/LICENSE`).
