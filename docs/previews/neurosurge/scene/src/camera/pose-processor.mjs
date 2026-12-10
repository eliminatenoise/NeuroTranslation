import {cameraAsset, openCameraVision} from './pose-assets.mjs';

// The worker and document use the same model, landmarks and observation rules.
export function createPoseProcessor(send, documentCanvas) {
  let closed = false;
  const emit = data => { if (!closed) send(data); };
  let detector;
  let bodyPose, isBodySelection, poseForSelection, observedWrists, observedArmGeometry, observedLimbPaths, limbVisible;
  let bodyHands, loadHandWeights, openHandHelper, handHelper;
  let handDetector, loadHandDetector, followHands, handSelections;
  let startingHandDetector, handUnavailable = false;
  let handRecovery, handHistory, loadHandAnchors, startingHandAnchors, handAnchors;
  let handSearch;
  let anchorsUnavailable = false;
  let runningMode = 'VIDEO';

  function disableHandAnchors() {
    anchorsUnavailable = true;
    const previous = handAnchors;
    handAnchors = null;
    try { previous?.tracker.close(); } catch { /* The graphics context may already be lost. */ }
  }

  async function receive(data) {
    if (closed) {
      data.frame?.close();
      return;
    }
    try {
      if (data.type === 'init') {
        const { fileset, PoseLandmarker, HandLandmarker } = await openCameraVision();
        ({ isBodySelection, poseForSelection, observedWrists, observedArmGeometry, observedLimbPaths } = await import('./limb-pose.mjs'));
        ({ followHands, handSelections } = await import('./hand-pose.mjs'));
        const {createHandRecovery} = await import('./hand-recovery.mjs');
        const {createHandHistory} = await import('./hand-history.mjs');
        const {createHandSearch} = await import('./hand-search.mjs');
        const {createLimbEvidence} = await import('./limb-evidence.mjs');
        limbVisible = createLimbEvidence();
        const handOptions = delegate => ({
          baseOptions: {delegate},
          runningMode: 'IMAGE', numHands: 2,
          minHandDetectionConfidence: .6, minHandPresenceConfidence: .6, minTrackingConfidence: .6
        });
        let handBytes;
        async function readHandWeights() {
          const url = cameraAsset('vendor/hand_landmarker.task');
          for (let attempt = 0; attempt < 2; attempt++) {
            let response;
            try {
              response = await fetch(url, attempt ? {cache: 'reload'} : undefined);
              if (response.ok) {
                const bytes = new Uint8Array(await response.arrayBuffer());
                if (bytes.length) return bytes;
                throw new Error('Hand model could not be opened.');
              }
            } catch (error) {
              if (attempt || error?.name === 'AbortError') throw error;
              continue;
            }
            if (attempt || response.headers.has('Retry-After') || ![408, 500, 502, 503, 504].includes(response.status)) break;
            try { await response.body?.cancel(); } catch { /* Body may already have closed. */ }
          }
          throw new Error('Hand model could not be opened.');
        }
        loadHandWeights = () => handBytes ??= readHandWeights();
        const loadHand = async (delegate, canvas) => {
          const options = handOptions(delegate);
          options.baseOptions.modelAssetBuffer = (await loadHandWeights()).slice();
          if (canvas) options.canvas = canvas;
          return HandLandmarker.createFromOptions(fileset, options);
        };
        loadHandDetector = () => loadHand('CPU', documentCanvas?.());
        const loadOptionalHandDetector = canvas => loadHand('GPU', canvas);
        handRecovery = createHandRecovery(loadOptionalHandDetector);
        handHistory = createHandHistory(loadOptionalHandDetector);
        handSearch = createHandSearch();
        const loadPose = (mode, delegate = 'CPU', canvas) => PoseLandmarker.createFromOptions(fileset, {
          baseOptions: { modelAssetPath: cameraAsset('vendor/pose_landmarker_lite.task'), delegate }, canvas,
          runningMode: mode, numPoses: 1, outputSegmentationMasks: false,
          minPoseDetectionConfidence: 0.6, minPosePresenceConfidence: 0.6, minTrackingConfidence: 0.6
        });
        loadHandAnchors = async () => {
          const canvas = documentCanvas?.(256, 256) ?? new OffscreenCanvas(256, 256);
          canvas.addEventListener('webglcontextlost', disableHandAnchors, {once: true});
          const tracker = await loadPose('IMAGE', 'GPU', canvas);
          const context = canvas.getContext('webgl2');
          if (anchorsUnavailable || !context || context.isContextLost()) {
            disableHandAnchors();
            tracker.close();
            return null;
          }
          return {tracker, context};
        };
        detector = await loadPose(runningMode, 'CPU', documentCanvas?.());
        if (closed) {
          detector.close();
          return;
        }
        emit({type: 'ready'});
      } else if (data.type === 'frame') {
        const {frame, timestamp, limb, selection} = data;
        try {
          let hands, handStatus, missingHands = false;
          const wantsHands = Object.hasOwn(handSelections, limb);
          const combined = limb === 'bodyAndHands';
          if (!wantsHands || !data.searchHands) handSearch.reset();
          const wait = data.waitForHand === true;
          if (wantsHands || combined) {
            // The optional model must not delay a later arm or leg selection.
            startingHandDetector ??= Promise.resolve().then(loadHandDetector).then(
              ready => { if (closed) ready.close(); else handDetector = ready; }, () => { handUnavailable = true; }
            );
            // A finite picture sequence needs its tracker before the first sample.
            if (wait) await startingHandDetector;
            if (wantsHands && handDetector && !handUnavailable) {
              try {
                hands = followHands(handDetector.detect(frame), limb, data.fingerAngles === true, frame);
              }
              catch { handUnavailable = true; }
            }
            handStatus = handUnavailable ? 'unavailable' : !handDetector ? 'loading' : undefined;
            missingHands = wantsHands && hands && handRecovery.available && handSelections[limb].some(part => !hands.paths?.[part]);
            if (wantsHands && !data.jointPoints) {
              if (missingHands && !anchorsUnavailable) {
                // Keep this image-only tracker separate from the arm and leg video history.
                startingHandAnchors ??= Promise.resolve().then(loadHandAnchors).then(ready => {
                  if (closed || anchorsUnavailable) ready?.tracker.close();
                  else handAnchors = ready;
                }).catch(disableHandAnchors);
                if (handAnchors && !anchorsUnavailable) {
                  try {
                    const points = handAnchors.tracker.detect(frame).landmarks[0];
                    if (handAnchors.context.isContextLost()) disableHandAnchors();
                    else {
                      const arms = poseForSelection(points, frame.width, frame.height, 'bothArms', side =>
                        limbVisible(frame, points, side, false));
                      hands = handRecovery.recover(frame, points, arms, limb, hands, data.fingerAngles === true);
                    }
                  } catch {
                    disableHandAnchors();
                  }
                }
              }
              if (hands) {
                hands = handHistory.keep(hands, frame, limb, selection, timestamp, data.fingerAngles === true);
                if (data.searchHands) hands = handSearch.search(hands,frame,limb,selection,timestamp,handDetector,data.fingerAngles === true);
              }
              emit({type: 'pose', result: hands?.pose ?? null, selection, timestamp,
                limbPaths: hands?.paths, handStatus, ...(hands?.handFacing && {handFacing: hands.handFacing}), ...(hands?.fingerAngles && {fingerAngles: hands.fingerAngles, fingerSources: hands.fingerSources})});
              return;
            }
          }
          // An occluded knee can inherit the other shin's position from VIDEO
          // tracking across frames. Identify the two knees anew in each image.
          const checkBothFeet = limb === 'bothKnees' || limb === 'armsAndKnees' || isBodySelection(limb);
          const mode = checkBothFeet || data.independent ? 'IMAGE' : 'VIDEO';
          if (runningMode !== mode) {
            await detector.setOptions({runningMode: mode});
            runningMode = mode;
          }
          const pose = runningMode === 'IMAGE' ? detector.detect(frame) : detector.detectForVideo(frame, timestamp);
          const points = pose.landmarks[0];
          const hasDetail = (side, allowPlainThigh) => limbVisible(frame, points, side,
            checkBothFeet && (side === 'leftLeg' || side === 'rightLeg'), allowPlainThigh);
          const selectedPose = choice => poseForSelection(points, frame.width, frame.height, choice, hasDetail);
          let arms;
          if (missingHands && points) {
            arms = selectedPose('bothArms');
            hands = handRecovery.recover(frame, points, arms, limb, hands, data.fingerAngles === true);
          }
          if (wantsHands && hands) {
            hands = handHistory.keep(hands, frame, limb, selection, timestamp, data.fingerAngles === true);
            if (data.searchHands) hands = handSearch.search(hands,frame,limb,selection,timestamp,handDetector,data.fingerAngles === true);
          }
          let body;
          if (isBodySelection(limb)) {
            bodyPose ??= (await import('./body-pose.mjs')).bodyPose;
            body = bodyPose(points, pose.worldLandmarks?.[0], frame.width, frame.height, hasDetail);
          }
          if (combined && body?.result && handDetector && !handUnavailable) {
            try {
              bodyHands ??= (await import('./body-hands.mjs')).createBodyHands(documentCanvas);
              if (!documentCanvas && typeof Worker === 'function') {
                openHandHelper ??= import('./hand-crop-channel.mjs').then(({createHandCropChannel}) => {
                  if (!closed) handHelper = createHandCropChannel(loadHandWeights());
                }).catch(() => undefined);
                if (wait) {
                  await openHandHelper;
                  await handHelper?.started;
                }
              }
              hands = await bodyHands(frame, points, handDetector, data.fingerAngles === true, handHelper);
            } catch {
              handUnavailable = true;
              handStatus = 'unavailable';
            }
          }
          let result = body ? body.result : wantsHands ? hands?.pose ?? null : selectedPose(limb);
          if (combined && hands?.pose) {
            const joints = {...result?.joints, ...hands.pose.joints};
            result = {...result, ...hands.pose, ...(Object.keys(joints).length && {joints})};
          }
          const message = {type: 'pose', result, selection, timestamp};
          if (body) message.bodyConfidence = body.confidence;
          if (data.traceHandDispatch === true) message.parallelHands = Boolean(hands?.usedHelper);
          if (hands?.handFacing) message.handFacing = hands.handFacing;
          if (hands?.fingerAngles) { message.fingerAngles = hands.fingerAngles; message.fingerSources = hands.fingerSources; }
          if (handStatus) message.handStatus = handStatus;
          if (data.limbPaths === true && result) {
            message.limbPaths = combined
              ? {...observedLimbPaths(points, body?.result), ...hands?.paths}
              : hands ? hands.paths : observedLimbPaths(points, result);
          }
          if (data.jointPoints === true) {
            const xy = Array(33).fill(null);
            for (let i = 0; i < xy.length; i++) {
              const p = points?.[i];
              if (p && p.visibility >= .65 && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1) {
                xy[i] = [p.x * frame.width, p.y * frame.height];
              }
            }
            // The forecast uses the same wrist evidence even when a different body part follows.
            const wrists = limb === 'bothArms' || limb === 'armsAndKnees' ? result : arms ?? selectedPose('bothArms');
            if (!wrists?.leftArm) xy[15] = null;
            if (!Number.isFinite(wrists?.joints?.r_elbow_flex)) xy[16] = null;
            message.xy = xy;
            if (data.spatialPoints === true) {
              // The pose model estimates hip-relative coordinates in metres.
              // Only return sites supported by this frame's image tracking.
              const modelPoints = pose.worldLandmarks?.[0];
              message.xyz = [11,12,13,14,15,16,23,24,25,26,27,28].map(i => {
                const p = modelPoints?.[i];
                return xy[i] && p && [p.x,p.y,p.z].every(Number.isFinite)
                  ? [1000*p.x,1000*p.y,1000*p.z] : null;
              });
            }

          }
          if (data.captureWrists === true && (result?.leftArm || Number.isFinite(result?.joints?.r_elbow_flex))) {
            message.wrists = observedWrists(points, frame.width, frame.height, result);
            message.armGeometry = observedArmGeometry(points, frame.width, frame.height, result);
          }
          emit(message);
        } finally {
          frame.close();
        }
      }
    } catch (error) {
      emit({type: 'error', message: String(error.message || error)});
    }
  }

  function close() {
    closed = true;
    detector?.close();
    handHelper?.close();
    handDetector?.close();
    disableHandAnchors();
  }

  return { receive, close };
}
