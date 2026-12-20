three.js r186 (MIT, https://threejs.org), downloaded from jsDelivr and kept here so the web needs no external CDN (strict CSP).
- `three.module.min.js`, `three.core.min.js`: build/ files; the import of `./three.core.js` was changed to the minified file.
- `OrbitControls.js`: examples/jsm/controls; its import of `three` was changed to `./three.module.min.js`.
