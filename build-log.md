# Build log — World's Worst Alarm Clock: Wake the Cat

Gate (from kit competition.yaml / RULES.txt): program writes /output/entry.png,
whole PNG or JPEG, at most 1 MiB and 1024x1024; no text in the picture;
original characters; judge weighs instant visual humour, expressive poses,
originality, uncluttered composition. Repo must be created after the
competition opened (2026-12-17T03:57:15Z); OSI license.

## Candidates considered
1. Clock shoving the cat's side (first thought — field-common, discarded)
2. Clock ringing, cat wearing earmuffs
3. Clock shouting through a megaphone into the cat's ear
4. Exhausted clock used as the cat's pillow
5. Cat's paw pressing the snooze button, eyes shut
6. Clock dragging the sun up over the horizon
7. Clock crashing cymbals, cat curls tighter
8. Cat asleep on top of the bells, muffling them
9. Cat's tail plugging the bell
10. Clock offering coffee and a fish, ignored

Chosen: 5, sharpened per loss lessons — the non-human character acts back
(paw pins snooze, blissful shut eyes) instead of merely ignoring; absurd
escalation already spent and visible (tipped megaphone, empty bucket,
puddle); one rare detail (toe beans pressing down, trembling double-image
minute hand); single gag readable at thumbnail size. Title is literal
prompt nouns plus readable emotion: "Frantic alarm clock, blissful orange cat".
No numerals or letters anywhere (tick marks only).

## Build and revision
- v1: pure-stdlib rasteriser (2x supersample, box downsample, zlib PNG) so
  the sandbox needs no Pillow. Rendered in ~27 s — too close to the 60 s
  wall budget — and the paw arm read as a baseball bat, sleep bubbles
  crossed the cat's face.
- Revision: scanline span fills for ellipses/polygons and stamped-circle
  lines (render ~2.8 s), two-segment cat arm from the shoulder, bubbles
  moved clear of the face, clock's free arm lowered, paw lifted so it sits
  on the snooze button. Second pass densified line stamps (scalloped arm)
  and moved bubbles to the far side of the head.
- Final image viewed at full size: screaming clock vs blissful cat with
  paw on its head reads instantly; composition uncluttered.

## Tests
- Two runs to separate output dirs: byte-identical entry.png.
- 1024x1024 RGB PNG, 52,528 bytes (gate: <= 1,048,576 bytes, <= 1024x1024).
- Negative test: guard exits 1 when the size constant exceeds 1024.
- Runtime ~2.8 s per run with `python3 -P -s main.py`.
