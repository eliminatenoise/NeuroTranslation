Membrane contact force
NeuroTranslate Mechanics research viewer · 10 December 2026

Open index.html for Simple or technical.html for Technical. For an offline copy,
extract the entire ZIP first. The Windows, macOS and Linux launchers open Simple
in your default browser. Both pages read their companion files locally. No server,
network connection, package installation or trained language model is required.

Choose a membrane and a plate height. Move the pressure slider to select an
observation. The slider orders observations by recorded pressure and breaks ties
by source row. Each row belongs to one design. The pressure readout uses kPa.
The underlying pressure values use Pa (1 kPa = 1,000 Pa). Heights and dimensions
use mm. Each of the four force readouts uses N. The arrows at the plate indicate
the sign of measured force. They have a fixed drawing length.

The 3D assembly keeps the silicone at its undeformed design dimensions. The
clear plate marks the set height. Drag rotates the view. Select Pan and drag to
move it. Pinch or use the wheel to zoom. With keyboard focus on the drawing,
the arrows rotate it, Shift and arrows pan it, + and - zoom, and Home resets.
Each design has a 70 mm outer radius. The contact patch and rings limit stretch.

Reuse the models and observations

models.js contains 22 fitted ridge coefficient vectors and their simulation
weights. Each fold excluded the selected design's force observations from the
regression and from fitting the simulation weight. force.js evaluates the
regression at the selected pressure and height, then applies the fitted weight
to the difference between simulated and regression force. Without supported
physics it returns only the curve. See Technical for the assessment and limits.

The files data/design-01.js through data/design-22.js each call
registerMembraneRows with a one-based design ID and a Base64 payload. Every
19-byte little-endian record preserves the following original values.

    Offset 0     uint16     original row, zero-based inside the design
    Offset 2     uint8      plate height, mm
    Offset 3     float32    recorded chamber gauge pressure, Pa
    Offset 7     float32    signed measured contact force, N
    Offset 11    float64    simulated contact force, N, or NaN if unavailable

Each model supplies thickness, contact radius, ring 1 centre radius and
half-width, and ring 2 centre radius and half-width in that order (mm).
Zeros denote absent rings. Rows with contradictory geometry were excluded.
Each of the 188,074 retained observations appears once.

Sources and rights

Gregory M. Campbell, Gentian Muhaxheri, Leonardo Ferreira Guilhoto,
Christian D. Santangelo, Paris Perdikaris, James Pikul and Mark Yim.
Active Learning Design: Modeling Force Output for Axisymmetric Soft
Pneumatic Actuators. IEEE Robotics and Automation Letters (2025).
Published study https://doi.org/10.1109/LRA.2025.3605089
Figures 1 and 2 and Table I https://arxiv.org/abs/2504.01156

Dryad data, version 7, CC0 1.0
https://doi.org/10.5061/dryad.jsxksn0mt
Compact characterization and simulated force arrays, MIT
https://github.com/gmcampbell/SPA_Design/tree/46cbdb0bfc33fc95aeff633f1d3ac36f57d8fc69
See AUTHORS-MIT-LICENSE.txt for the original notice. The viewer includes an
original dimension-based drawing. The authors' photographs and figures can
be examined in the linked paper.

The project dedicates its viewer, drawing code and fitted coefficients
under CC0 1.0. See PROJECT-LICENSE.txt. Source materials retain their terms.
