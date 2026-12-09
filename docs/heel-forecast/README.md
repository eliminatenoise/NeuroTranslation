# Heel forecasts on compliant ground

Open **index.html** in a browser or use the Windows, macOS or Linux launcher. Choose a treadmill setting and move **Forecast starts at**. Select **Reveal measured heel** to compare the recorded height with the linear and compact forecasts. **Technical** opens the measurements, model and study details.

Select **3D path** to see the heel’s movement from the forecast’s start. Drag to rotate. Select **Pan** and drag to move the view. Use the zoom buttons to change scale and **Reset view** to start over. With the plot focused, arrow keys rotate, Shift and the arrow keys pan, plus and minus zoom, and Home resets the view. The 3D error is the distance from each forecast to the recorded heel position after 100 milliseconds.

The viewer’s examples come from one person outside the fitting and development groups. The package contains eight of that person’s walking cycles. The viewer computes the forecasts locally. To run the same computation on the included example with Node.js, enter `node run.mjs example.json A`. Replace **A** with **B** to use the second training run.

The example has five readings at −150, −100, −60, −30 and 0 milliseconds, relative to the issue time. Each reading has a left and right heel position in the original x, y and z axes in millimetres. The treadmill speed is 0.8 or 1.0 m/s. The optional clearance field holds the current left and right heel heights above the corresponding belts, also in millimetres. Use a null clearance to forecast from heel history. The output gives both three-dimensional positions in millimetres 100 milliseconds ahead.

The compact weights are in **weights.npz**. The JavaScript file **runtime-data.js** contains the same FP32 weights, the linear reference coefficients and the selected recordings. **results.json** contains the development scores and exact data and code licences.

The model, viewer and project-authored materials are available under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The included optical recordings are adapted from Angelidou and colleagues under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The project selected gait cycles, kept the heel marker positions, expressed time relative to each cycle and averaged the three markers on each belt to obtain its height. [Source dataset](https://doi.org/10.6084/m9.figshare.27180288.v1) · [Study methods](https://doi.org/10.1038/s41597-025-04433-x)
