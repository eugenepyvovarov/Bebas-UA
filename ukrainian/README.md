# Naranja Condensed UA

An all-caps Ukrainian extension of **Bebas Neue Regular v2.000 (2018)**. It retains v2's existing glyph outlines, metrics, and Latin shaping, and adds all 33 Ukrainian letters in both cases. Lowercase input displays as capitals, just as in the original display font; the underlying Unicode text is unchanged.

![Naranja Condensed UA specimen, showing the Ukrainian alphabet and mixed Latin and Ukrainian text](specimen.png)

See the [Ukrainian quote specimen](../README.md#ukrainian-specimen) for lines from plays by Лесь Подерв’янський.

| Format | Use |
| --- | --- |
| [TTF](fonts/NaranjaCondensedUA-Regular.ttf) | Desktop installation and print |
| [WOFF2](fonts/NaranjaCondensedUA-Regular.woff2) | Web, recommended |
| [WOFF](fonts/NaranjaCondensedUA-Regular.woff) | Web, legacy browser fallback |

Install **Naranja Condensed UA Regular** from the TTF. To self-host on the web, serve the font and [SIL Open Font License](OFL.txt) with your assets:

```css
@font-face {
  font-family: "Naranja Condensed UA";
  src: url("NaranjaCondensedUA-Regular.woff2") format("woff2"),
       url("NaranjaCondensedUA-Regular.woff") format("woff");
  font-style: normal;
  font-weight: 400;
  font-display: swap;
}
```

This is not an official Bebas release. Bebas Neue is a trademark of Dharma Type. The fork's parent repository covers the original Bebas (2005); this font uses the separately published Bebas Neue v2.000 as its actual base. The older 2014-based build initially used on Sweet Naranja is a different font and is not included in the release downloads.

## Design and source

- **Base:** [Bebas Neue v2.000 Regular TTF](https://github.com/dharmatype/Bebas-Neue/blob/46e72cec95ee599f72c0de4a12cfe64828949236/fonts/BebasNeue%282018%29ByDhamraType/ttf/BebasNeue-Regular.ttf) by Ryoichi Tsunekawa / Dharma Type. The project keeps the pinned input in [`sources/`](sources/).
- **Additional outlines:** adapted from the [2014 Fontfabric family](https://github.com/dharmatype/Bebas-Neue/tree/46e72cec95ee599f72c0de4a12cfe64828949236/fonts/BebasNeue%282014%29ByFontFabric) where the letters are not available in v2, with their weight brought closer to v2's. The donor TTF's embedded licence identifies it as SIL OFL 1.1. The input is included unchanged.
- **Ukrainian construction:** `Г Ґ Є Ї П` use new constructions matched to the v2 shapes. `І` and the other Ukrainian letters with identical Latin shapes reuse the v2 glyphs directly. The font targets Ukrainian, not full Cyrillic coverage.

## Rebuild and verify

From this directory, with [`uv`](https://docs.astral.sh/uv/) installed:

```sh
uv run --script build.py
uv run --script verify.py
sha256sum -c SHA256SUMS
```

The builder pins both source hashes and produces reproducible TTF, WOFF and WOFF2 binaries. Verification covers all Ukrainian letter code points, apostrophes, the euro sign, the numero sign, digits, decomposed accents, and preservation of the upstream v2 outlines, glyph IDs, metrics, and representative Latin shaping. [Open the specimen HTML](specimen.html) from a local HTTP server to try the webfont.
