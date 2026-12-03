# Movement Mirror camera source recovery

## Technical

Open **C · Follow movement**. A request for a selected camera uses that camera’s device ID. A missing-device error disables **Start camera** for that source and keeps the choice visible. Select another camera or **Browser default**, or wait for the original device to reappear in the browser’s **Camera** list. Select **Start camera** to make a new video-only request. Permission and busy-device errors leave Start available. Check browser permissions or release the device before retrying.

The comparison used simulated phone and USB cameras in Chromium on Linux. It checked selection and requests. Physical cameras were outside this test.
