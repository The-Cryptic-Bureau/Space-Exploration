# Shaped constellation puzzle - prototype v1

- Player chart: Star_Chart_Player_v1.pdf
- Cutting sheet: Constellation_Shaped_Windows_v1.pdf
- Designer only: Constellation_Designer_Key_v1.pdf

Print both player sheets on US letter at 100% / Actual size, with identical settings.
Measure the one-inch bars. Use opaque cardstock for the cutting sheet. Before play,
cut the solid card borders and remove each dashed interior. Keep the four arrows and
named reference label on each card. No extra holes; no Aquila island or bridge.
Use printed face up and rotate. Match the named corner to Vega, Deneb or Altair,
then align the other corners. Count every dot exposed in the complete opening.
The card sizes are 4 x 4 inches; observation pages remain separately 4 x 6 inches.

## Geometry and limits
One common gnomonic projection, centred at RA 19.6h, declination +27 degrees, east
left. All 23 selected target nodes retained: Lyra 6, Cygnus 9, Aquila 8. Counts are
chosen plotted-outline counts, not all stars within constellation boundaries.
Close companions simplified as one node in the existing selection.

The final chart has 414 plotted stars. Background stars are selected, not relocated.
Stars are omitted within the windows and a clearance margin, near printed labels,
near other dots, and at two positions that introduced possible alternate patterns.
Aquila's central triangle has no printed dots. Every window has one exterior and
zero interior holes, with only its intended answer stars exposed.

geometry-audit-v1.json stores every plotted HIP/coordinate, window polygon, four
alignment HIPs, named reference HIP, exclusions, counts and digital clearance.
The search exhaustively enumerates correspondences satisfying all six pair-distance
bounds (+/- 6 pt), fixing the named corner on its named star. Any rigid placement
with centre error <= 3 pt per mark must satisfy those bounds. No alternative
correspondence remains; arbitrary rotations and reflections are covered. This
proves uniqueness of the star correspondence under those conditions, not a single
mathematical position within the tolerance. 3 pt is about 1.06 mm, not a measured
cutting or player-alignment tolerance. Named starting stars are prototype scaffolding.

Digital count/geometry checks, PDF size/text checks and visual review passed.
Physical print, cutting, alignment and player testing NOT performed. Final dates,
observation notes and code ordering remain unassigned. Keep the designer key separate.

## Source and attribution
HYG v4.1, David Nash / Astronexus, CC BY-SA 4.0:
https://github.com/astronexus/HYG-Database
https://creativecommons.org/licenses/by-sa/4.0/
Adaptations: catalogue subset, simplified companions, projection, background exclusions,
window outlines and layout. The adapted chart is shared under the same licence.
No names/claims of Indigenous constellation traditions apply to this selected trio.

Build from the project root:
`python source/build_shaped_constellation_puzzle_v1.py`
Dependencies: numpy, shapely, reportlab, pypdf; Poppler for PNG previews.
Inputs: source/star-chart-v1/bright-stars-hyg-v41.json and
assets/lyra-cygnus-aquila-v1/selected-stars-v1.json. IBM Plex Mono fonts from the
shared EscapeBackpack/Fonts directory. See the builder for exact deterministic rules.
