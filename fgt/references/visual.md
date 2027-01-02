# Transfer the six fields to other visual work

Choose a unit with its own purpose and acceptance test. Keep relationships meaningful for the medium. Physical connectivity and manufacturing tolerances apply only to physical parts. Preserve dependency direction even when recording both endpoints. A layout can use a single named relation shared by two rows.

## A responsive card

The title may wrap. The action must stay reachable. These are example design choices in CSS pixels. Set the origin at the upper left, X right and Y down. Let W be card width and H the measured title height after wrapping. Use the following rows as the plan.

| ID | Name | Function | Links | Geometry | Check |
| --- | --- | --- | --- | --- | --- |
| A1 | Card | Group one item | Contains T1 and B1 | Width W, height H + 88 | All children inside with 16 px outer padding |
| T1 | Title | Identify the item | In A1, above B1 | At (16,16), width W − 32, height H | Full title readable, including long words |
| B1 | Open | Primary action | In A1, follows T1 | At (16,28 + H), width W − 32, height 44 | Gap to T1 is 12 px, no overlap |

At W = 320 and H = 48 the button starts at y = 76 and ends at 120. The card ends at 136. If H becomes 72, move the button and lower edge down 24 together. Implement with content flow. Test the saved UI with short and long titles at 320 and 640 px and inspect focus and activation. Arithmetic predicts placement. Only a rendered check can confirm the text fits.

## Illustration and local edits

For a poster, define the canvas, crop and reading order. Reserve a title band before placing the subject. In a 1000 × 1500 px example reserve y = 0–299 for T1. Keep the topmost visible tip of the subject S1 at y ≥ 340. Include its outline and effects in this test. Anchor the shadow to the subject's contact points. Inspect the final crop and thumbnail. If the title grows, revise the reserve and the subject anchor together.

For an edit, identify the change region, allowed transition band and protected regions. Define which takes priority at overlaps. If a protected hand covers a sleeve, subtract the hand from the sleeve mask. Compare outside the allowed mask against the original at matched dimensions and color space. Inspect boundary texture and shadows separately. Specify an appropriate comparison tolerance before lossy encoding.

## Diagrams, data and time

- **Diagram or chart.** Give source records stable keys. Bind each mark, label and connector to the correct key and scale. Route lines from named ports around labels. Reverse the sort order and verify that values and labels travel together. Compare against the original data and inspect at final size.
- **Slides.** Use a shared grid and link claims to figures, captions and source notes. Check reading order, baseline alignment, overflow and figure identity after export.
- **Animation.** Keep a single prop ID across shots. Record support, contact frames, occlusion and camera separately. If a cup rests on the table through frame 23 and follows the hand from frame 24, align the two transforms at transfer. Inspect frames 23–25 and playback for jumps, drift or duplication. A hidden cup still exists.

Use an existing layout manifest, layer list or shot sheet when it can carry these relationships. Avoid creating a second editable plan.
