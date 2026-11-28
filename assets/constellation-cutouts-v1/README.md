# Constellation cutout prototype v1

Player materials: Inuit_Star_Chart_Letter_v1.pdf and
Inuit_Constellation_Cutouts_Letter_v1.pdf. Print both at 100% / Actual size. Each includes
a one-inch scale check. Prepare the three opaque cards and remove all dashed openings
before play. The small sights align to ringed reference stars; only the main window
supplies the star count. See PP-011 / PP-012 for full design state.

Inuit_Chart_Designer_Review_v1.pdf is an answer/fit key. Do not pack with player materials.
The chart/masks are a mechanism prototype; no dated observation note or final envelope
code is assigned. The existing PP-010 page template has not been altered.

## Astronomical source and licence
HYG v4.1, David Nash / Astronexus. Original file:
https://raw.githubusercontent.com/astronexus/HYG-Database/main/hyg/CURRENT/hygdata_v41.csv
Project: https://github.com/astronexus/HYG-Database
Licence: Creative Commons Attribution-ShareAlike 4.0 International:
https://creativecommons.org/licenses/by-sa/4.0/

Local subset: source/star-chart-v1/bright-stars-hyg-v41.json (magnitude <= 6,
declination >= -25 degrees, HIP identifier present). Downloaded 2026-10-21.
This subset and the projected chart data are adaptations under the same CC BY-SA 4.0.
Modifications: selected stars, gnomonic projection, independent field rotations/scales,
cartographic thinning and omission of faint neighbours inside counting regions. Real
positions are used; this is not a complete magnitude-limited or simultaneous night sky.
The Tukturjuit image uses seven printed marks; Mizar's nearby visual companion is omitted.
No Inuit constellation lines or traditional artwork have been copied from an atlas.
Constellation selection/cultural references remain in Q-005; catalogue coordinates do
not independently validate a cultural identification.

## Build
Use Python with numpy, reportlab and pypdf:
`python source/build_constellation_cutouts_v1.py`
The bundled Codex Python has these dependencies. IBM Plex Mono fonts are read from
../EscapeBackpack/Fonts/IBM_Plex_Mono. PDFs are vector with embedded fonts.
Render with Poppler, for example:
`pdftoppm -scale-to 1400 -singlefile -png assets/constellation-cutouts-v1/Inuit_Star_Chart_Letter_v1.pdf assets/constellation-cutouts-v1/chart-preview`
The overview image is a side-by-side composite of chart/cutting-sheet renders.

## Digital checks and limits
geometry-audit-v1.json includes printed stars, all transforms, windows, anchors, counts,
matching results and side-length lower bounds. All nine ringed references are considered
as candidates. For every unintended reference triple, triangle side discrepancies imply
per-star centre errors greater than the 4 pt search tolerance. Side differences within
the intended triangle likewise rule out wrong correspondences at that tolerance. These
bounds apply regardless of translation, rotation or reflection. The intended fit is exact.
There are no alternate ringed triples within the stated tolerance. All three windows
expose the intended counts (Aagjuuk 2, Tukturjuit 7, Ullaktut 3); order not assigned.

4 pt is about 1.41 mm, a modelled centre tolerance, not a demonstrated hand-cutting
allowance. The physical sight-hole radius is 6 pt (diameter about 4.23 mm). Correct
centering should show the ring within the sight. Unequal print scaling, cutter errors,
opacity, actual readability and whether users understand the action require a paper test.
Rendered pages and text bounds were checked; no physical print/playtest is recorded.
