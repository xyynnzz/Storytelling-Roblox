# V9.8 — AI Dynamic Asset Creator
Before writing scenes, extract every required prop from the script, including held items, furniture and vehicles. Inspect `scripts/benda.py` and its registrations first. Reuse stock where suitable; otherwise design a new prop with a stable `custom_` ID and an `aset` array. Do not silently omit or substitute an essential object.

Use declarative shapes only (no generated executable code). Coordinates are local world units: origin at ground contact for furniture/vehicles or grip for handheld items; negative y is up. Shapes are drawn in order, back to front. `box`: [x,y,width,height]; `ellipse`: [cx,cy,rx,ry]; `polygon` and `line`: flat x,y pairs. Each part has RGB `color` (three integers 0–255). Maximum 100 parts. Match the classic blocky silhouette, muted palette and outline of stock props. Reuse exactly the same geometry and ID in every scene where the object recurs. Keep a project-local inventory of IDs, geometry, intended scale and anchor. No engine modifications needed.

Example scene `benda` entry (gift box):
```json
{"jenis":"custom_hadiah","x":0,"y":800,"tetap":true,"aset":[{"shape":"box","coords":[-45,-75,90,75],"color":[170,125,155]},{"shape":"box","coords":[-8,-75,16,75],"color":[235,210,145]},{"shape":"box","coords":[-50,-80,100,15],"color":[190,145,175]}]}
```
For actor `bawa`, use the same `jenis` and `aset` fields with `tangan` and `rot` as needed. The renderer follows the hand. World props support existing movement, scale, layer and timing fields. Shape-level articulation and automatic physics are not provided; use existing scripted motion. Validate all parts, render draft stills, inspect silhouettes, scale, grip and continuity; correct before final render. If the environment cannot render, report the limitation. Never claim a prop exists merely because it is named in JSON.
