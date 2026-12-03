# Movement Mirror simultaneous touch

## Technical

In the touch controls, hold **Out** and tap **Activate**, or touch **Activate** first and hold **Out** before releasing the Activate finger. Lift that finger over **Activate**. The game can accept a valid release during a two-touch gesture when the browser supplies no click. It uses the tap position and pointer identity to distinguish the release from a drag or a duplicate click. An ordinary single touch uses the browser’s click.

We checked both orders from **Play Lite preview** in Linux Chromium with software drawing and emulated touch. Chromium delivered both pointer releases without an Activate click. Activate first advanced the tutorial from 1/10 to 2/10 with a simulated left hip flexion. Out first advanced it from 2/10 to 3/10 with a simulated right hip flexion. A single tap delivered one browser click and a simulated activation. Physical phones and tablets were outside this check.
