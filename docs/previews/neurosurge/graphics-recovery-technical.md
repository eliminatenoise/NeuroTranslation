# Movement Mirror graphics recovery

## Technical

Choose [Play Full preview or Play Lite](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/) to open the experimental game. For offline use, download the matching ZIP from the [current release](https://github.com/eliminatenoise/NeuroTranslation/releases/tag/movement-mirror-touch-pressure-20261204). Compare its SHA-256 with the [checksum file](https://github.com/eliminatenoise/NeuroTranslation/releases/download/movement-mirror-touch-pressure-20261204/SHA256SUMS), then extract the ZIP. With Node.js 18 or newer installed, run the launcher for your operating system from the edition folder.

Full and Lite share the renderer change. On WebGL context loss, initialize the Canvas 2D pixel buffer before inserting the fallback canvas. Dispose of the fallback if later sizing fails. When the browser restores WebGL, the original canvas draws the scene again.

For the [earlier graphics recovery release](https://github.com/eliminatenoise/NeuroTranslation/releases/tag/movement-mirror-graphics-recovery-20261204), desktop Chromium tested Full at 390 × 844 CSS pixels and a device pixel ratio of 3, giving a 1170 × 2532 backing surface. Desktop WebKit tested Lite at 390 × 740 CSS pixels and a ratio of 2, giving a 780 × 1480 backing surface. After one deliberately failed pixel-buffer allocation, both routes returned to WebGL with no remaining overlay. A second loss without the injected failure drew Canvas 2D frames before restoration. Both earlier Linux ZIPs started with WebGL disabled in Chromium, drew at 1170 × 2532 pixels and accepted the View control.

Both current ZIPs started through their Linux launchers in desktop Chromium with WebGL disabled, drew at 640 × 1136 pixels at 320 × 568 CSS pixels and device pixel ratio 2, and advanced the tutorial on the first target tap. Physical phones and native Windows and macOS launcher execution remain unverified.
