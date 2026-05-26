# SoftwareX paper: sentry-uav

Manuscript for the third article of the doctoral thesis: a SoftwareX Original
Software Publication describing the `sentry-uav` Python package.

## Build

```bash
cd paper
latexmk -pdf -bibtex main.tex
```

`main.tex` uses `elsarticle` (the standard Elsevier class accepted by
SoftwareX). The bibliography is in `refs.bib` and follows
`elsarticle-num.bst`.

## Status

Draft v1, structured per SoftwareX template:

1. Required Metadata table
2. Motivation and significance
3. Software description (architecture + functionalities)
4. Illustrative examples
5. Impact
6. Conclusions

## Pending before submission

- Replace the placeholder Required Metadata link in C3 with the actual
  v0.1.0 release URL after the first GitHub Release.
- Replace `sentry2026article2` placeholder with the real DOI / preprint
  link once article 2 is on arXiv.
- Build the package logo / architecture figure (currently a fbox stub).
- Run the actual reproducibility script over the 86 held-out videos and
  paste the numbers in Section 4 (currently quotes the spec numbers).
- Spell-check, journal-specific cover letter, graphical abstract.
