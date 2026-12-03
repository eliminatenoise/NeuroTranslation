# Movement Mirror generated-study navigation

## Technical

Press **F** or tap **Command**, enter `generate walk` or `generate run`, and submit it. Leaving the page dismisses that study and cancels its playback. A model response that arrives after dismissal stays available for a later request and cannot reopen the departed study. On return from browser history, choose **Resume (Esc)** before issuing another command.

We tested the normal Play Lite link in Linux Chromium with software drawing and emulated touch. Browser Back restored the original document from its back/forward cache after `generate run` had loaded. The modal was closed and the game showed Resume. In a separate check we sent controlled page departure and return events while the original model weights were held. The study stayed closed after the response arrived. The camera chooser still showed **Start camera** when opened and made zero media requests before consent.
