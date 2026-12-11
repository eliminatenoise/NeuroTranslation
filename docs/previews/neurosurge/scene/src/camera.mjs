import {createPoseChannel} from './camera/pose-channel.mjs';
import {waitForVisibleCameraFocus} from './camera/permission-focus.mjs';
import {createPointView} from './camera/point-view.mjs';
import {bindPersonalHand} from './joint/untimed-hand/camera-session.mjs';
// Opt-in control. No camera, worker, or model asset is opened during construction.
import {bindLiveBends} from './joint/movement/bends/live-bends.mjs';
import {bindFingerFeedback} from './joint/fingers/live.mjs';
import {bindCuePractice} from './joint/cues/practice.mjs';
import {bindMovementPaths} from './joint/paths/live.mjs';
import {createLimbTake, createTakeTimeline, createVideoTakeWindow, pictureOffsetMs, TAKE_LIMIT_MS} from './camera/limb-take.mjs';
import {createCameraPreview} from './camera/preview.mjs';
import {ankleNames, bodyAndHandsChoice, bodyTrackingChoice, calibratedPose, hipJoints, isBodySelection, kneeJoints, sideLegs, trackedLimbs, trackingChoices} from './camera/limb-pose.mjs';
import {captureSource, readKeyframes, MAX_LOCAL_VIDEO_BYTES} from './joint/media.mjs';
import {handSelections, handTrackingMessages} from './camera/hand-pose.mjs';
const MAX_FRAME_AGE_MS = 1200;
const FRAME_TIMEOUT_MS = 15000;
const POLL_INTERVAL_MS = 90;
const MIN_FRAME_INTERVAL_MS = 50;
const WAITING_FOR_VIDEO = 'Camera on. Waiting for video.';
const SELECTED_CAMERA_UNAVAILABLE = 'Camera off. The selected camera is unavailable. Choose another camera.';
const WAITING_FOR_PERMISSION = 'Allow video to move the avatar. Video stays on this device.';
const WAITING_FOR_CAMERA_FOCUS = 'Return to the game to start camera tracking.';
const CAMERA_AWAY = 'Camera off. You switched away from the game.';
const WAITING_FOR_CLIP_FRAME = 'Waiting for a current video frame.';
const choices = {bodyPose: bodyTrackingChoice, bodyAndHands: bodyAndHandsChoice, ...trackingChoices};
const partName = limb => ankleNames[limb] ?? choices[limb].name;
function createTrackingFeedback(document) {
  const list = document.createElement('ul');
  list.setAttribute('role', 'list');
  list.setAttribute('aria-label', 'Tracking by limb');
  list.style.cssText = 'margin:6px 0;padding:0;list-style:none';
  const items = new Map();
  for (const limb of [...choices.armsAndKnees.parts, ...Object.keys(hipJoints), ...Object.keys(ankleNames), ...handSelections.bothHands]) {
    const row = document.createElement('li');
    const name = document.createElement('span');
    const state = document.createElement('strong');
    name.textContent = partName(limb);
    state.style.textAlign = 'right';
    row.style.cssText = 'display:none;justify-content:space-between;gap:5px;padding:2px 0;border-bottom:1px solid #40586a';
    row.append(name, state);
    list.appendChild(row);
    items.set(limb, {row, state});
  }
  list.hidden = true;
  return {
    element: list,
    clear() { list.hidden = true; },
    show(parts, observed, accepted, recorded = false, liveBodyKnees = null, handFacing = null) {
      const followed = trackedLimbs(accepted);
      const seen = trackedLimbs(observed);
      for (const [limb, {row, state}] of items) {
        const selected = parts.includes(limb);
        const display = selected ? 'flex' : 'none';
        if (row.style.display !== display) row.style.display = display;
        if (!selected) continue;
        const following = followed.includes(limb);
        const knee = kneeJoints[limb]?.[0];
        const waitingForKnee = !following && seen.includes(limb) && knee;
        const count = Object.keys(accepted?.[limb] ?? {}).length;
        let label = (limb === 'leftHand' || limb === 'rightHand') && count > 0 && count < 14
          ? 'Following '+count+' of 14 joint controls' : 'Following';
        if (following && handFacing?.[limb] === 'palm') label += ' · Palm faces camera';
        if (following && handFacing?.[limb] === 'back') label += ' · Back of hand faces camera';
        if (!following) {
          if (waitingForKnee) {
            if (liveBodyKnees?.[knee]?.calibrated) label = 'Checking knee position';
            else label = recorded ? 'Waiting for a bend' : 'Show a bend';
          }
          else label = recorded ? 'No usable pose' : 'Bring into view';
        }
        if (state.textContent !== label) {
          state.textContent = label;
          state.style.color = following ? '#a5f3db' : waitingForKnee ? '#ffe0a1' : '#d9e6ef';
        }
      }
      list.hidden = false;
    }
  };
}

export function createCameraCapture({ onPose, onArmPose, openForecast, returnFocus = () => {},
  useSessionDrawing = () => null, host = document.body }) {
  let current = null, panel, video, preview, feedback, status, startButton, button, select, disposed = false;
  let setup, controls, setupToggle, compactStop, setupHidden = false;
  let forecastButton, searchLabel, searchHands;
  let cameraWrap, cameraSelect, cameraListRequest = 0, unavailableCameraId = '';
  let sourceMode = 'camera', sourceSelect, fileWrap, fileInput, videoSave, videoSaveStatus, videoTake;
  let pictureWrap, pictureFiles, pictureTimes, pictureNames, pictureSave, pictureTake;
  let limb = 'rightArm', lastLimbChoice = limb, bodyOptions, selection = 0;
  let take, liveBends, fingerFeedback, movementPaths, cuePractice, glovePractice, personalHand, pointView;
  let gloveModule, gloveLoadAttempts = 0, gloveLoadNotice;
  function cancelGloveLoad() {
    gloveLoadNotice?.remove();
    gloveLoadNotice = null;
  }
  function beginGlovePractice(target) {
    cancelGloveLoad();
    if (glovePractice) {
      glovePractice.source(sourceMode, limb);
      glovePractice.begin(target);
      return;
    }
    const notice = document.createElement('p');
    const text = document.createElement('span');
    text.setAttribute('role', 'status');
    const retry = document.createElement('button');
    retry.type = 'button';
    retry.textContent = 'Retry comparison';
    retry.hidden = true;
    notice.append(text, ' ', retry);
    personalHand.element.before(notice);
    gloveLoadNotice = notice;
    let loading = false;
    async function load() {
      if (loading) return;
      loading = true;
      retry.setAttribute('aria-disabled', 'true');
      text.textContent = 'Opening the hand comparison…';
      if (!gloveModule) {
        const url = new URL('./joint/glove/camera.mjs', import.meta.url);
        if (gloveLoadAttempts) url.searchParams.set('retry', String(gloveLoadAttempts));
        gloveLoadAttempts++;
        gloveModule = import(url.href).catch(error => { gloveModule = null; throw error; });
      }
      let module;
      try { module = await gloveModule; }
      catch {
        if (gloveLoadNotice === notice) {
          text.textContent = 'The hand comparison could not load.';
          loading = false;
          retry.removeAttribute('aria-disabled');
          retry.hidden = false;
        }
        return;
      }
      if (gloveLoadNotice !== notice) return;
      const returnToStart = document.activeElement === retry;
      glovePractice = module.bindGlovePractice(document);
      notice.replaceWith(glovePractice.element);
      gloveLoadNotice = null;
      glovePractice.source(sourceMode, limb);
      try { glovePractice.begin(target); }
      catch (error) { status.textContent = error.message; }
      if (returnToStart && !startButton.hidden) startButton.focus({preventScroll:true});
    }
    retry.addEventListener('click', load);
    load();
  }
  const emit = onPose || (result => onArmPose({joints: result?.joints ?? null}));
  const clearPose = () => { preview?.clear(); feedback?.clear(); emit(null); };
  function clearVideoTake() {
    videoTake = null;
    if (videoSave) videoSave.disabled = true;
    if (videoSaveStatus) videoSaveStatus.textContent = '';
  }
  function clearPictureTake() {
    pictureTake = null;
    if (pictureSave) pictureSave.hidden = true;
  }
  function clearFiles() {
    clearVideoTake();
    clearPictureTake();
    fileInput.value = '';
    pictureFiles.value = '';
    pictureTimes.value = '';
    pictureNames.replaceChildren();
    pictureNames.hidden = true;
  }
  const framing = () => choices[limb].frame + (kneeJoints[limb]?.length === 1 &&
    !current?.knees[kneeJoints[limb][0]]?.ready ? ' First show a clear bend.' : '');
  function updateHandSearch() {
    if (!searchLabel) return;
    searchLabel.hidden = sourceMode === 'stills' || !Object.hasOwn(handSelections, limb);
    if (searchLabel.hidden) searchHands.checked = false;
  }
  function beforeStart() {
    if (sourceMode === 'stills') return 'Choose two or more pictures and set their times, then select Track pictures.';
    if (sourceMode === 'clip') return 'Choose a video file, then select Play video. The file stays on this device.';
    if (isBodySelection(limb)) return framing() + ' Start camera asks for video only. Video stays on this device. ' +
      'Choose Hide camera setup to use touch controls while following.';
    return framing() + ' Select Start camera when ready. Video stays on this device.';
  }
  function selectedCameraUnavailable() {
    return sourceMode === 'camera' && unavailableCameraId !== '' && cameraSelect.value === unavailableCameraId;
  }
  function updateStartAvailability() {
    startButton.disabled = startButton.hidden || selectedCameraUnavailable();
  }
  function updateCameraChooser() {
    cameraWrap.hidden = sourceMode !== 'camera' || cameraSelect.options.length < 2;
    cameraSelect.disabled = current !== null;
  }
  async function refreshCameras() {
    if (disposed || document.hidden || !panel || panel.hidden || sourceMode !== 'camera' ||
        typeof navigator.mediaDevices?.enumerateDevices !== 'function') return;
    const request = ++cameraListRequest;
    let devices;
    try { devices = await navigator.mediaDevices.enumerateDevices(); }
    catch { return; }
    if (disposed || document.hidden || panel.hidden || sourceMode !== 'camera' || request !== cameraListRequest) return;
    const cameras = devices.filter(device => device.kind === 'videoinput' && device.deviceId);
    // Some browsers hide the list after the stream stops. Keep choices learned while it was open.
    if (!cameras.length) return;
    const wasUnavailable = selectedCameraUnavailable();
    if (cameras.some(camera => camera.deviceId === unavailableCameraId)) unavailableCameraId = '';
    const selected = cameraSelect.value;
    const selectedMissing = Boolean(selected) && !cameras.some(camera => camera.deviceId === selected);
    cameraSelect.replaceChildren(new Option('Browser default', ''));
    for (const [index, camera] of cameras.entries()) {
      cameraSelect.add(new Option(camera.label || 'Camera ' + (index + 1), camera.deviceId));
    }
    if (selectedMissing) {
      unavailableCameraId = selected;
      cameraSelect.add(new Option('Camera unavailable', selected));
    }
    cameraSelect.value = selected;
    updateCameraChooser();
    const unavailable = selectedCameraUnavailable();
    if (unavailable && document.activeElement === startButton) cameraSelect.focus({preventScroll:true});
    updateStartAvailability();
    if (!current && wasUnavailable !== unavailable) {
      status.textContent = unavailable ? SELECTED_CAMERA_UNAVAILABLE : beforeStart();
    }
  }
  function trackingMessage(result) {
    if (!result) return framing();
    if (isBodySelection(limb)) {
      const count = trackedLimbs(result).length;
      if (count !== choices[limb].parts.length) {
        return 'Following ' + count + ' of ' + choices[limb].parts.length + ' regions. Check the limbs listed below.';
      }
      return limb === 'bodyAndHands' ? 'Following your body and fingers.' : 'Following both arms, hips, knees and ankles.';
    }
    if (limb === 'armsAndKnees' || limb === 'bothHands' || Object.hasOwn(sideLegs, limb)) {
      const visible = trackedLimbs(result).map(side => partName(side).toLowerCase());
      if (visible.length < choices[limb].parts.length) return 'Following ' + visible.join(', ') + '. ' + framing();
    }
    if (limb === 'bothArms' && !result.leftArm) return 'Right arm tracking. Bring your left elbow and wrist into view.';
    if (limb === 'bothArms' && !result.joints) return 'Left arm tracking. Bring your right elbow and wrist into view.';
    if (limb === 'bothKnees' && !Object.hasOwn(result.joints, 'knee_ext_L')) return 'Right knee tracking. Show a clear bend with your left knee and ankle in view.';
    if (limb === 'bothKnees' && !Object.hasOwn(result.joints, 'knee_ext_R')) return 'Left knee tracking. Show a clear bend with your right knee and ankle in view.';
    return choices[limb].motion + ' tracking.';
  }
  function resetTracking(session, expiresAt) {
    clearTimeout(session.watchdog);
    session.poseExpiresAt = undefined;
    if (expiresAt!==undefined) pointView?.reset();
    liveBends?.reset();
    fingerFeedback?.reset();
    movementPaths?.reset();
    cuePractice?.reset();glovePractice?.reset();personalHand?.reset();
    take?.observe(null, expiresAt, expiresAt !== undefined);
    session.knees = {};
    clearPose();
  }
  function watchFrame(session, capturedAt) {
    clearTimeout(session.watchdog);
    const expiresAt = capturedAt + MAX_FRAME_AGE_MS;
    session.poseExpiresAt = expiresAt;
    session.watchdog = setTimeout(() => {
      if (current !== session || session.poseExpiresAt !== expiresAt) return;
      const waiting = session.lastFrameAt === capturedAt;
      resetTracking(session, expiresAt);
      if (session.kind === 'clip') show(WAITING_FOR_CLIP_FRAME, true);
      else show(waiting ? WAITING_FOR_VIDEO : framing(), true);
    }, Math.max(0, expiresAt - performance.now()));
  }
  function choose(value, fromChooser = false) {
    if (!Object.hasOwn(choices, value) || value === limb) return;
    if (isBodySelection(value) && sourceMode !== 'camera') return;
    // Selecting a limb in the game gives it manual control without changing the camera's field of view.
    if (isBodySelection(limb) && !fromChooser) return;
    take?.interrupt('Take cancelled on limb change.');
    if (!current && !fromChooser) return;
    cancelGloveLoad();
    limb = value;
    if (!isBodySelection(limb)) lastLimbChoice = limb;
    movementPaths?.source(sourceMode, limb);
    cuePractice?.source(sourceMode, limb);glovePractice?.source(sourceMode, limb);personalHand?.source(sourceMode, limb);
    updateHandSearch();
    clearVideoTake();
    clearPictureTake();
    selection++;
    select.value = value;
    if (current) {
      if (current.kind === 'clip') {
        current.capture?.reset('Limb changed.');
        return;
      }
      if (current.kind === 'stills') {
        stop('Limb changed. Select Track pictures to start again.');
        return;
      }
      resetTracking(current);
      if (!current.stream) {
        show(WAITING_FOR_PERMISSION, true);
        return;
      }
      const waiting = current.stream?.getVideoTracks()[0]?.muted ||
        performance.now() - current.lastFrameAt >= MAX_FRAME_AGE_MS;
      show(waiting ? WAITING_FOR_VIDEO : framing(), true);
    } else show(beforeStart(), false);
  }

  function updateSetup(canHide) {
    if (!canHide) setupHidden = false;
    if (setupToggle.hidden === canHide) setupToggle.hidden = !canHide;
    if (setup.hidden === setupHidden) return;
    setup.hidden = controls.hidden = setupHidden;
    compactStop.hidden = !setupHidden;
    setupToggle.textContent = setupHidden ? 'Show camera setup' : 'Hide camera setup';
    setupToggle.setAttribute('aria-expanded', String(!setupHidden));
    // Keep a small visible video while following. A hidden video may stop presenting frames.
    preview.element.style.width = setupHidden ? '72px' : '';
    preview.element.style.marginTop = setupHidden ? '6px' : '';
  }

  function show(message, active) {
    if (!panel) {
      panel = document.createElement('section');
      panel.id = 'ns-motion-camera';
      // Clicking a status message keeps keyboard focus in the recorder until the player returns to the scene.
      panel.tabIndex = -1;
      panel.setAttribute('aria-label', 'Motion recorder');
      Object.assign(panel.style, {
        position: 'fixed', right: '12px', top: '12px', zIndex: '20000', width: 'min(230px, 84vw)',
        padding: '10px', borderRadius: '6px', border: '1px solid #8296aa', background: '#152430',
        color: '#fff', font: '14px/1.4 system-ui, sans-serif', pointerEvents: 'auto'
      });
      panel.style.maxHeight = 'calc(100dvh - 46px)';
      panel.style.overflowY = 'auto';
      panel.style.overflowAnchor = 'none';
      video = document.createElement('video');
      video.autoplay = true;
      video.muted = true;
      video.playsInline = true;
      video.setAttribute('aria-label', 'Mirrored camera preview');
      preview = createCameraPreview(video);
      setup = document.createElement('div');
      setup.id = 'ns-motion-camera-setup';
      controls = document.createElement('div');
      controls.id = 'ns-motion-camera-feedback';
      setupToggle = document.createElement('button');
      setupToggle.type = 'button';
      setupToggle.textContent = 'Hide camera setup';
      setupToggle.setAttribute('aria-controls', setup.id + ' ' + controls.id);
      setupToggle.setAttribute('aria-expanded', 'true');
      setupToggle.style.minHeight = '44px';
      setupToggle.addEventListener('click', () => {
        setupHidden = !setupHidden;
        updateSetup(true);
      });
      compactStop = document.createElement('button');
      compactStop.type = 'button';
      compactStop.textContent = 'Stop camera';
      compactStop.hidden = true;
      compactStop.style.minHeight = '44px';
      compactStop.addEventListener('click', () => {
        close();
        returnFocus();
      });
      pointView = createPointView(document,video);
      feedback = createTrackingFeedback(document);
      status = document.createElement('div');
      status.setAttribute('role', 'status');
      startButton = document.createElement('button');
      startButton.type = 'button';
      startButton.addEventListener('click', startSelected);
      if (openForecast) {
        forecastButton=document.createElement('button');
        forecastButton.type='button';
        forecastButton.textContent='Forecast a tracked point';
        forecastButton.addEventListener('click',()=>{if (!current) openForecast();});
      }
      button = document.createElement('button');
      button.type = 'button';
      button.style.marginTop = '6px';
      button.addEventListener('click', event => {
        const keyboardStop = current?.kind === 'camera' && event.detail === 0;
        if (!current && sourceMode === 'camera') take.clear();
        if (current) stop();
        else {
          clearFiles();
          panel.hidden = true;
        }
        if (!keyboardStop) returnFocus();
      });
      const sourceLabel = document.createElement('label');
      sourceLabel.style.display = 'block';
      sourceLabel.append('Source ');
      sourceSelect = document.createElement('select');
      sourceSelect.add(new Option('Live camera', 'camera'));
      sourceSelect.add(new Option('Recorded video', 'clip'));
      sourceSelect.add(new Option('Timed pictures', 'stills'));
      sourceSelect.addEventListener('change', () => {
        cancelGloveLoad();
        if (current || take?.playing) stop();
        clearVideoTake();
        clearPictureTake();
        sourceMode = sourceSelect.value;
        if (isBodySelection(limb) && sourceMode !== 'camera') choose(lastLimbChoice, true);
        else show(beforeStart(), false);
        refreshCameras();
      });
      sourceLabel.append(sourceSelect);
      cameraWrap = document.createElement('div');
      const cameraLabel = document.createElement('label');
      cameraLabel.append('Camera ');
      cameraSelect = document.createElement('select');
      cameraSelect.style.maxWidth = '100%';
      cameraSelect.add(new Option('Browser default', ''));
      cameraSelect.addEventListener('change', () => {
        updateStartAvailability();
        status.textContent = selectedCameraUnavailable() ? SELECTED_CAMERA_UNAVAILABLE : beforeStart();
      });
      cameraLabel.append(cameraSelect);
      cameraWrap.append(cameraLabel);
      const cameraHelp = document.createElement('small');
      cameraHelp.style.display = 'block';
      cameraHelp.textContent = 'Stop tracking to switch cameras. A connected phone appears here if your browser lists it.';
      cameraWrap.append(cameraHelp);
      navigator.mediaDevices?.addEventListener?.('devicechange', refreshCameras);
      fileWrap = document.createElement('label');
      fileWrap.append('Local video ');
      fileInput = document.createElement('input');
      fileInput.type = 'file';
      fileInput.accept = 'video/*';
      fileInput.style.display = 'block';
      fileInput.style.maxWidth = '100%';
      fileInput.addEventListener('change', () => {
        clearVideoTake();
        show(beforeStart(), false);
      });
      fileWrap.append(fileInput);
      pictureWrap = document.createElement('div');
      const pictureLabel = document.createElement('label');
      pictureLabel.append('Local pictures ');
      pictureFiles = document.createElement('input');
      pictureFiles.type = 'file';
      pictureFiles.accept = 'image/*';
      pictureFiles.multiple = true;
      pictureFiles.style.display = 'block';
      pictureFiles.style.maxWidth = '100%';
      pictureLabel.append(pictureFiles);
      pictureNames = document.createElement('ol');
      pictureNames.setAttribute('aria-label', 'Selected pictures in time-entry order');
      Object.assign(pictureNames.style, {maxHeight:'6rem', overflowY:'auto', overflowWrap:'anywhere'});
      pictureNames.tabIndex = 0;
      pictureNames.hidden = true;
      const timeLabel = document.createElement('label');
      timeLabel.append('Picture times (seconds) ');
      pictureTimes = document.createElement('input');
      pictureTimes.type = 'text';
      pictureTimes.autocomplete = 'off';
      pictureTimes.placeholder = '0, 0.5, 1.25';
      pictureTimes.style.display = 'block';
      pictureTimes.style.maxWidth = '100%';
      timeLabel.append(pictureTimes);
      const timeHelp = document.createElement('p');
      timeHelp.textContent = 'Enter one time per picture in the order above, or leave this blank and name each file with its time, such as 0.5.jpg.';
      timeHelp.id = 'ns-picture-times-help';
      pictureTimes.setAttribute('aria-describedby', timeHelp.id);
      pictureWrap.append(pictureLabel, pictureNames, timeLabel, timeHelp);
      function recheckPictures() {
        if (sourceMode !== 'stills') return;
        clearPictureTake();
        if (current?.kind === 'stills') stop();
        show(beforeStart(), false);
      }
      pictureFiles.addEventListener('change', () => {
        pictureNames.replaceChildren();
        pictureNames.hidden = !pictureFiles.files.length;
        for (const file of pictureFiles.files) {
          const name = document.createElement('li');
          name.textContent = file.name;
          pictureNames.append(name);
        }
        recheckPictures();
      });
      pictureTimes.addEventListener('input', recheckPictures);
      const label = document.createElement('label');
      label.style.display = 'block';
      label.append('Follow ');
      select = document.createElement('select');
      bodyOptions = ['bodyPose', 'bodyAndHands'].map(value => new Option(choices[value].name + ' (live)', value));
      for (const [value, choice] of Object.entries(trackingChoices)) select.add(new Option(choice.name, value));
      select.value = limb;
      let pointerChoice = false;
      select.addEventListener('pointerdown', () => { pointerChoice = true; });
      select.addEventListener('keydown', () => { pointerChoice = false; });
      select.addEventListener('blur', () => { pointerChoice = false; });
      select.addEventListener('change', () => {
        const sendFocusBack = current && (pointerChoice || document.activeElement !== select);
        choose(select.value, true);
        if (sendFocusBack) returnFocus();
      });
      label.append(select);
      searchLabel = document.createElement('label');
      searchLabel.style.cssText = 'margin:4px 0';
      searchHands = document.createElement('input');
      searchHands.type = 'checkbox';
      searchLabel.append(searchHands, ' Search smaller image regions for missing hands (slower)');
      searchHands.addEventListener('change', () => {
        selection++;
        if (current?.kind === 'clip') current.capture?.reset('Hand search changed.');
        else if (current?.stream) resetTracking(current);
      });
      const videoTakeControls = document.createElement('div');
      videoSaveStatus = document.createElement('div');
      videoSaveStatus.setAttribute('role', 'status');
      videoSave = document.createElement('button');
      videoSave.type = 'button';
      videoSave.style.marginTop = '6px';
      videoSave.textContent = 'Save video take';
      videoSave.addEventListener('click', () => {
        if (current?.kind === 'clip' && !video.seeking) videoTake?.advance(video.currentTime * 1000);
        const movement = video.seeking ? null : videoTake?.finish();
        if (!movement) {
          videoSave.disabled = !videoTake?.hasSamples;
          videoSaveStatus.textContent = 'Play a section with at least two tracked frames for the selected limbs.';
          return;
        }
        take.save(movement, choices[limb].name, 'video');
        videoSaveStatus.textContent = 'Video take saved. Press F and type “replay my take”.';
        returnFocus();
      });
      videoTakeControls.append(videoSave, videoSaveStatus);
      pictureSave = document.createElement('button');
      pictureSave.type = 'button';
      pictureSave.textContent = 'Save picture take';
      pictureSave.addEventListener('click', () => {
        if (!pictureTake || current || sourceMode !== 'stills') return;
        take.save(pictureTake, choices[limb].name, 'pictures');
        show('Picture take saved. Press F and type “replay my take”.', false);
        returnFocus();
      });
      setup.append(sourceLabel, label, searchLabel, cameraWrap, fileWrap, pictureWrap);
      controls.append(startButton, button);
      take = createLimbTake({
        panel: controls, emit, returnFocus,
        onFinish: () => stop(),
        onReplay(side) {
          limb = side;
          if (Object.hasOwn(trackingChoices, side)) lastLimbChoice = side;
          select.value = side;
        }
      });
      controls.append(status, feedback.element, videoTakeControls, pictureSave, pointView.element);
      if (forecastButton) controls.append(forecastButton);
      liveBends = bindLiveBends(document);
      fingerFeedback = bindFingerFeedback(document);
      movementPaths = bindMovementPaths(document);
      cuePractice = bindCuePractice(document);personalHand=bindPersonalHand(document);
      controls.append(liveBends.element, fingerFeedback.element, movementPaths.element, cuePractice.element, personalHand.element);
      panel.append(setupToggle, ' ', compactStop, setup, preview.element, controls);
      host.appendChild(panel);
    }
    for (const [index, option] of bodyOptions.entries()) {
      if (sourceMode === 'camera' && !option.parentNode) select.add(option, index);
      if (sourceMode !== 'camera' && option.parentNode) option.remove();
    }
    if (select.value !== limb) select.value = limb;
    updateHandSearch();
    panel.hidden = false;
    liveBends.source(sourceMode === 'camera');
    fingerFeedback.source(sourceMode, limb);
    movementPaths.source(sourceMode, limb);
    cuePractice.source(sourceMode, limb);glovePractice?.source(sourceMode, limb);personalHand.source(sourceMode, limb);
    pointView.source(sourceMode,active);
    const recorded = sourceMode === 'clip';
    const pictures = sourceMode === 'stills';
    updateCameraChooser();
    preview.element.hidden = !video.srcObject && !video.getAttribute('src');
    fileWrap.hidden = !recorded;
    fileInput.disabled = active;
    pictureWrap.hidden = !pictures;
    pictureFiles.disabled = pictureTimes.disabled = active;
    const activeCamera = active && current?.kind === 'camera';
    const cameraReady = activeCamera && Boolean(video.srcObject);
    let shownMessage = message;
    if (activeCamera && !cameraReady) {
      shownMessage = current.stream ? WAITING_FOR_CAMERA_FOCUS : WAITING_FOR_PERMISSION;
    } else if (!active && selectedCameraUnavailable()) {
      shownMessage = SELECTED_CAMERA_UNAVAILABLE;
    }
    if (status.textContent !== shownMessage) status.textContent = shownMessage;
    // Preserve the keyboard path across a live start or stop, including device loss.
    const focusStop = sourceMode === 'camera' && active && document.activeElement === startButton;
    const focusStart = sourceMode === 'camera' && !active && startButton.hidden && document.activeElement === button;
    const canHideSetup = cameraReady && isBodySelection(limb);
    const focusAfterCameraLoss = !active && (document.activeElement === setupToggle || document.activeElement === compactStop);
    updateSetup(canHideSetup);
    startButton.textContent = pictures ? 'Track pictures' : recorded ? 'Play video' : 'Start camera';
    startButton.hidden = active;
    updateStartAvailability();
    if (forecastButton) forecastButton.hidden=active || sourceMode!=='camera' || Boolean(fileInput.files?.length || pictureFiles.files?.length);
    button.textContent = active ? (pictures ? 'Stop tracking' : recorded ? 'Stop video' : 'Stop camera') : 'Dismiss';
    if (focusStop) button.focus({preventScroll:true});
    if (focusStart || focusAfterCameraLoss) {
      (startButton.disabled ? cameraSelect : startButton).focus({preventScroll:true});
    }
    videoSave.hidden = !recorded || (!active && !videoTake?.hasSamples);
    videoSave.disabled = !videoTake?.hasSamples;
    videoSaveStatus.hidden = !recorded;
    pictureSave.hidden = !pictures || !pictureTake;
    const canRecord = sourceMode === 'camera';
    take.setCamera(cameraReady && canRecord, limb, choices[limb].name, !canRecord);
  }

  function stop(message) {
    cancelGloveLoad();
    liveBends?.source(false);
    fingerFeedback?.source(null, null);
    movementPaths?.source(null, null);
    cuePractice?.source(null, null);glovePractice?.clear();personalHand?.stop();
    take?.interrupt('Take cancelled.');
    const session = current;
    current = null;
    if (session) {
      session.cancelFocusWait?.();
      clearTimeout(session.timer);
      if (session.frameCallback !== undefined) video.cancelVideoFrameCallback(session.frameCallback);
      clearTimeout(session.watchdog);
      clearTimeout(session.workerDeadline);
      if (session.kind === 'clip') {
        if (!video.seeking) videoTake?.advance(video.currentTime * 1000);
        video.removeEventListener('pause', session.pause);
        video.removeEventListener('play', session.play);
        video.removeEventListener('seeking', session.seek);
        video.removeEventListener('timeupdate', session.timeupdate);
        session.capture?.stop();
      } else if (session.kind === 'stills') {
        session.capture?.stop();
      } else {
        session.worker?.terminate();
        session.frameTime = null;
        for (const track of session.stream?.getTracks() || []) track.stop();
        video.pause();
        video.srcObject = null;
      }
      session.releaseDrawing?.();
      clearPose();
    }
    if (panel) show(message ?? (session?.kind === 'stills' ? 'Picture tracking stopped.' :
      session?.kind === 'clip' ? 'Video stopped.' : 'Camera off.'), false);
  }

  function failed(session, message) {
    if (current !== session) return;
    const saved = session.kind === 'camera' && session.stream && take?.keepRecording();
    stop(saved ? message + ' Partial take kept in this tab. Press F, type “replay my take”, and press Enter.' : message);
  }

  function canReadVideo(session) {
    return video.readyState >= 2 && video.videoWidth > 0 && video.videoHeight > 0 &&
      !session.stream.getVideoTracks()[0]?.muted;
  }

  function noVideo(session) {
    failed(session, 'Camera off. The video stream stopped delivering frames.');
  }

  function pollFrame(session) {
    if (current !== session) return;
    if (canReadVideo(session)) {
      const quality = video.getVideoPlaybackQuality?.();
      const displayed = quality ? quality.totalVideoFrames - quality.droppedVideoFrames : null;
      // The playback clock can advance even while the image is frozen.
      const frame = displayed ?? video.currentTime;
      if ((displayed === null || displayed > 0) && frame !== session.lastPolledFrame) {
        session.lastPolledFrame = frame;
        sendFrame(session);
        return;
      }
    }
    if (performance.now() - session.lastFrameAt >= FRAME_TIMEOUT_MS) noVideo(session);
    else waitForFrame(session);
  }

  function waitForFrame(session) {
    if (current !== session) return;
    if (!session.usesPresentedFrames) {
      session.timer = setTimeout(() => pollFrame(session), POLL_INTERVAL_MS);
      return;
    }
    // Request a new video frame only when the previous inference is finished.
    // Keep a separate deadline because a frozen stream may never call back.
    const nextFrame = (_now, {presentedFrames}) => {
      session.frameCallback = undefined;
      if (current !== session) return;
      if (!canReadVideo(session) || (session.presentedFrames !== undefined &&
          (presentedFrames <= session.presentedFrames || performance.now() - session.lastFrameAt < MIN_FRAME_INTERVAL_MS))) {
        session.frameCallback = video.requestVideoFrameCallback(nextFrame);
        return;
      }
      session.presentedFrames = presentedFrames;
      clearTimeout(session.timer);
      sendFrame(session);
    };
    const remaining = Math.max(0, FRAME_TIMEOUT_MS - (performance.now() - session.lastFrameAt));
    session.timer = setTimeout(() => noVideo(session), remaining);
    session.frameCallback = video.requestVideoFrameCallback(nextFrame);
  }

  async function sendFrame(session) {
    try {
      const scale = Math.min(1, 640 / Math.max(video.videoWidth, video.videoHeight));
      // Bind the grab to its consent interval and side before bitmap creation yields.
      const frameTime = performance.now(), frameLimb = limb, frameSelection = selection;
      const searchThisFrame = searchHands.checked && Object.hasOwn(handSelections, frameLimb);
      const captureWrists = take?.recording && (frameLimb === 'rightArm' || frameLimb === 'leftArm' ||
        frameLimb === 'bothArms' || frameLimb === 'armsAndKnees' || frameLimb === 'bodyAndHands');
      session.lastFrameAt = frameTime;
      session.workerDeadline = setTimeout(() => failed(session, 'Camera off. The video frame could not be read in time.'), FRAME_TIMEOUT_MS);
      const frame = await createImageBitmap(video, {
        resizeWidth: Math.max(1, Math.round(video.videoWidth * scale)),
        resizeHeight: Math.max(1, Math.round(video.videoHeight * scale))
      });
      if (current !== session) return frame.close();
      try {
        clearTimeout(session.workerDeadline);
        session.frameTime = frameTime;
        session.frameSize = [frame.width, frame.height];
        const message = {type: 'frame', frame, timestamp: frameTime, limb: frameLimb,
          selection: frameSelection, limbPaths: true};
        if (liveBends?.wantsPoints()) message.jointPoints = true;
        if (fingerFeedback?.wants() || cuePractice?.wants() || glovePractice?.wants() || personalHand?.wants()) message.fingerAngles = true;
        if (captureWrists) message.captureWrists = true;
        if (searchThisFrame) message.searchHands = true;
        session.worker.postMessage(message, [frame]);
        session.workerDeadline = setTimeout(() => failed(session, 'Camera off. The local pose tracker stopped responding.'), FRAME_TIMEOUT_MS);
      } catch (error) {
        frame.close();
        throw error;
      }
    } catch {
      failed(session, 'Camera off. The browser could not read a video frame.');
    }
  }

  async function start() {
    if (disposed || current || document.hidden) return;
    if (take?.playing) { stop(); return; }
    if (selectedCameraUnavailable()) {
      show(SELECTED_CAMERA_UNAVAILABLE, false);
      return;
    }
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      show('Camera unavailable. Open the preview on localhost or HTTPS in a browser with camera access.', false);
      return;
    }
    if (typeof createImageBitmap !== 'function') {
      show('Camera unavailable. This browser cannot prepare video frames for tracking.', false);
      return;
    }
    const deviceId = cameraSelect.value;
    const session = {kind: 'camera', lastPolledFrame: -1, knees: {},
      usesPresentedFrames: typeof video.requestVideoFrameCallback === 'function' &&
        typeof video.cancelVideoFrameCallback === 'function'};
    video.controls = false;
    video.autoplay = true;
    video.setAttribute('aria-label', 'Mirrored camera preview');
    preview.setMirrored(true);
    current = session;
    show(WAITING_FOR_PERMISSION, true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({video: {
        width: {ideal: 640}, height: {ideal: 480}, frameRate: {ideal: 15, max: 30},
        ...(deviceId ? {deviceId: {exact: deviceId}} : {facingMode: {ideal: 'user'}})
      }, audio: false});
      if (current !== session || document.hidden) {
        stream.getTracks().forEach(track => track.stop());
        if (document.hidden) failed(session, CAMERA_AWAY);
        return;
      }
      session.stream = stream;
      const track = stream.getVideoTracks()[0];
      if (!track || track.readyState === 'ended') throw new DOMException('No camera track', 'NotFoundError');
      refreshCameras();
      track.addEventListener('ended', () => failed(session, 'Camera disconnected.'), {once: true});
      stream.addEventListener('inactive', () => failed(session, 'Camera stream ended.'), {once: true});
      track.addEventListener('mute', () => {
        if (current !== session || !video.srcObject) return;
        selection++;
        resetTracking(session);
        show(WAITING_FOR_VIDEO, true);
      });
      // Browser permission UI may still have focus when it grants the stream.
      if (!document.hasFocus()) {
        track.enabled = false;
        show(WAITING_FOR_CAMERA_FOCUS, true);
        const focus = waitForVisibleCameraFocus();
        session.cancelFocusWait = focus.cancel;
        const ready = await focus.ready;
        session.cancelFocusWait = null;
        if (!ready) {
          failed(session, CAMERA_AWAY);
          return;
        }
      }
      if (current !== session) return;
      if (document.hidden || !document.hasFocus()) {
        failed(session, CAMERA_AWAY);
        return;
      }
      if (track.readyState === 'ended') throw new DOMException('No camera track', 'NotFoundError');
      session.releaseDrawing = useSessionDrawing();
      track.enabled = true;
      video.srcObject = stream;
      show('Camera on. Loading the local pose tracker…', true);
      session.workerDeadline = setTimeout(() => noVideo(session), FRAME_TIMEOUT_MS);
      await video.play();
      if (current !== session) return;
      clearTimeout(session.workerDeadline);
      const worker = createPoseChannel();
      session.worker = worker;
      const trackerFailed = () => failed(session, 'Camera off. The local tracker could not run. Check browser WebGL support and the preview files.');
      worker.onerror = trackerFailed;
      worker.onmessageerror = trackerFailed;
      worker.onmessage = ({data}) => {
        if (current !== session) return;
        if (data.type === 'pose' && (session.frameTime == null || data.timestamp !== session.frameTime)) return;
        clearTimeout(session.workerDeadline);
        if (data.type === 'error') return trackerFailed();
        if (data.type === 'ready') {
          session.lastFrameAt = performance.now();
          show(framing(), true);
          watchFrame(session, session.lastFrameAt);
          if (session.usesPresentedFrames) waitForFrame(session);
          else pollFrame(session);
        } else if (data.type === 'pose') {
          // A selection can change (and change back) while inference is in flight.
          const capturedAt = session.frameTime;
          session.frameTime = null;
          if (data.selection !== selection) return waitForFrame(session);
          const now = performance.now();
          if (track.muted || now - capturedAt >= MAX_FRAME_AGE_MS) {
            // An expired reply cannot supply an observation on the capture clock.
            if (track.muted) resetTracking(session);
            else if (session.poseExpiresAt !== undefined) resetTracking(session, session.poseExpiresAt);
            show(WAITING_FOR_VIDEO, true);
            return waitForFrame(session);
          }
          const observed = data.result;
          const tracked = calibratedPose(session.knees, limb, observed, capturedAt);
          let result = tracked;
          if (liveBends?.wantsPoints()) result = liveBends.observe(capturedAt, data.xy, result);
          if (cuePractice?.wants()) cuePractice.observe(capturedAt, data.fingerAngles);
          if (glovePractice?.wants()) glovePractice.observe(capturedAt, data.fingerAngles);
          if (personalHand?.wants()) personalHand.observe(capturedAt, data.fingerAngles, data.limbPaths);
          if (fingerFeedback?.wants()) result = fingerFeedback.observe(capturedAt, data.fingerAngles, result, data.fingerSources);
          emit(result, limb, capturedAt);
          const paths = movementPaths?.observe(capturedAt, data.limbPaths, ...session.frameSize);
          preview.draw(data.limbPaths, result, ...session.frameSize, paths);
          feedback.show(choices[limb].parts, observed, tracked, false, isBodySelection(limb) ? session.knees : null, data.handFacing);
          take.observe(tracked, capturedAt, false, data.wrists, data.armGeometry);
          const message = limb === 'bodyAndHands' && data.handStatus === 'unavailable'
            ? trackingMessage(result) + ' Finger tracking is unavailable.'
            : limb === 'bodyAndHands' && data.handStatus === 'loading'
              ? trackingMessage(result) + ' Loading finger tracking.'
              : handTrackingMessages[data.handStatus] ?? trackingMessage(result);
          if (status.textContent !== message) status.textContent = message;
          watchFrame(session, capturedAt);
          waitForFrame(session);
        }
      };
      worker.postMessage({type: 'init'});
      session.workerDeadline = setTimeout(trackerFailed, 45000);
    } catch (error) {
      const reason = {
        NotAllowedError: 'Camera off. The camera permission was denied or blocked by the browser.',
        NotFoundError: 'Camera off. No video camera was found.',
        NotReadableError: 'Camera off. The device is busy or unavailable.'
      }[error.name];
      const missing = deviceId && !session.stream && (error.name === 'NotFoundError' ||
        (error.name === 'OverconstrainedError' && error.constraint === 'deviceId'));
      if (missing && current === session) {
        unavailableCameraId = deviceId;
        cameraListRequest++;
      }
      failed(session, missing ? SELECTED_CAMERA_UNAVAILABLE :
        reason || 'Camera off. The browser could not start the camera or local tracker.');
    }
  }

  function startClip() {
    if (disposed || current) return;
    const file = fileInput.files?.[0];
    if (!file) { show(beforeStart(), false); fileInput.focus(); return; }
    if (file.size > MAX_LOCAL_VIDEO_BYTES) {
      show('Choose a video no larger than 512 MiB.', false);
      return;
    }
    if (!window.Worker || !window.OffscreenCanvas || typeof createImageBitmap !== 'function' ||
        typeof video.requestVideoFrameCallback !== 'function') {
      show('Recorded video needs a browser with video frame and worker support.', false);
      return;
    }
    take?.interrupt('Replay stopped.');
    clearVideoTake();
    video.controls = true;
    video.autoplay = false;
    video.setAttribute('aria-label', 'Recorded video preview');
    preview.setMirrored(false);
    const session = {kind: 'clip', knees: {}};
    current = session;
    show('Opening the video on this device.', true);
    session.pause = () => session.capture?.reset('Video paused.');
    session.play = () => { if (current === session) show(WAITING_FOR_CLIP_FRAME, true); };
    session.seek = () => clearVideoTake();
    session.timeupdate = () => {
      if (video.seeking || !videoTake) return;
      videoTake.advance(video.currentTime * 1000);
      videoSave.disabled = !videoTake.hasSamples;
    };
    video.addEventListener('pause', session.pause);
    video.addEventListener('play', session.play);
    video.addEventListener('seeking', session.seek);
    video.addEventListener('timeupdate', session.timeupdate);
    session.capture = captureSource({
      kind: 'clip', video, clip: file, getLimb: () => limb, captureWrists: true,
      getHandSearch: () => searchHands.checked && Object.hasOwn(handSelections, limb),
      getFingerAngles: () => Boolean(fingerFeedback?.wants() || cuePractice?.wants() || glovePractice?.wants() || personalHand?.wants()),
      onStatus() { if (current === session && !video.paused) show(WAITING_FOR_CLIP_FRAME, true); },
      onReset() {
        if (current !== session) return;
        resetTracking(session);
        show(video.paused ? 'Video paused. Press Play to continue.' : WAITING_FOR_CLIP_FRAME, true);
      },
      onFrame(frame) {
        if (current !== session || video.paused || video.seeking) return;
        if ((video.currentTime - frame.t) * 1000 >= MAX_FRAME_AGE_MS) {
          resetTracking(session);
          show(WAITING_FOR_CLIP_FRAME, true);
          return;
        }
        const tracked = calibratedPose(session.knees, limb, frame.pose, frame.t * 1000);
        videoTake ??= createVideoTakeWindow(limb, MAX_FRAME_AGE_MS);
        videoTake.observe(tracked, frame.t * 1000, frame.wrists, frame.armGeometry);
        if (cuePractice?.wants()) cuePractice.observe(frame.t*1000,frame.fingerAngles);
        if (glovePractice?.wants()) glovePractice.observe(frame.t*1000,frame.fingerAngles);
        if (personalHand?.wants()) personalHand.observe(frame.t*1000,frame.fingerAngles,frame.limbPaths);
        const result = fingerFeedback?.wants() ? fingerFeedback.observe(frame.t*1000,frame.fingerAngles,tracked,frame.fingerSources) : tracked;
        emit(result, limb);
        const paths=movementPaths?.observe(frame.t*1000,frame.limbPaths,frame.w,frame.h);
        preview.draw(frame.limbPaths, result, frame.w, frame.h,paths);
        feedback.show(choices[limb].parts, frame.pose, tracked, true, null, frame.handFacing);
        show(handTrackingMessages[frame.handStatus] ??
          (result ? 'Following the selected limb in the video.' : 'No usable pose in this frame.'), true);
        session.lastFrameAt = performance.now();
        watchFrame(session, session.lastFrameAt);
      },
      onEnd() { failed(session, 'Video ended. Select Play video to replay it.'); },
      onError(message) { clearVideoTake(); failed(session, 'Video stopped. ' + message); },
    });
  }

  function startPictures() {
    if (disposed || current) return;
    clearPictureTake();
    let stills;
    try {
      stills = readKeyframes([...pictureFiles.files], pictureTimes.value, {minimum:2});
    } catch (error) {
      show(error.message, false);
      return;
    }
    const startTime = stills[0].t;
    const duration = pictureOffsetMs(stills.at(-1).t, startTime);
    if (duration > TAKE_LIMIT_MS) {
      show('Use picture times no more than eight seconds apart from first to last.', false);
      return;
    }
    if (!window.Worker || !window.OffscreenCanvas || typeof createImageBitmap !== 'function') {
      show('Timed pictures need a browser with image decoding and worker support.', false);
      return;
    }
    take.interrupt('Replay stopped.');
    const session = {kind: 'stills', limb, knees: {}};
    const timeline = createTakeTimeline(limb, 0, {includeEnd: true});
    current = session;
    show('Opening the picture tracker on this device.', true);
    session.capture = captureSource({
      kind: 'stills', video, stills, getLimb: () => session.limb, captureWrists: true,
      onStatus(message) { if (current === session) show(message, true); },
      onFrame(frame) {
        if (current !== session) return;
        const time = pictureOffsetMs(frame.t, startTime);
        const pose = calibratedPose(session.knees, session.limb, frame.pose, time);
        session.handStatus = frame.handStatus;
        timeline.observe(pose, time, false, frame.wrists, frame.armGeometry);
        show('Read ' + frame.id + ' of ' + stills.length + ' pictures.', true);
      },
      onEnd() {
        if (current !== session) return;
        pictureTake = timeline.finish(duration);
        stop(pictureTake ? pictureTake.count + ' of ' + stills.length + ' pictures had a usable pose. Choose Save picture take.' :
          handTrackingMessages[session.handStatus] ?? 'Too few pictures showed the selected limbs. Choose clearer pictures or one limb.');
      },
      onError(message) { failed(session, 'Picture tracking stopped. ' + message); },
    });
  }

  function startSelected() {
    if (sourceMode === 'stills') return startPictures();
    return sourceMode === 'clip' ? startClip() : start();
  }

  function leave() { cancelGloveLoad(); if (current || take?.playing) stop(); }
  function close() {
    if (fileInput) clearFiles();
    leave();
    if (panel) panel.hidden = true;
  }
  function stopUnfocusedCamera() {
    if (current?.kind !== 'camera') return;
    // A visible permission prompt may move focus without leaving the tab.
    if (document.hidden || video.srcObject) failed(current, CAMERA_AWAY);
  }
  function onVisibilityChange() {
    if (!document.hidden) {
      // Device changes can go unreported while this tab is hidden. Never restart capture here.
      refreshCameras();
      return;
    }
    clearVideoTake();
    clearPictureTake();
    stopUnfocusedCamera();
    leave();
  }
  function forget() {
    if (fileInput) clearFiles();
    leave();
    take?.clear();pointView?.clear();
  }
  function prepareReplay(hasTarget) {
    if (disposed || document.hidden || current || (!take && !hasTarget)) return false;
    if (!take || sourceMode !== 'camera' || panel.hidden) {
      sourceMode = 'camera';
      show('Camera off.', false);
      sourceSelect.value = sourceMode;
    }
    return true;
  }
  window.addEventListener('blur', stopUnfocusedCamera);
  window.addEventListener('pagehide', forget);
  document.addEventListener('visibilitychange', onVisibilityChange);
  return {
    openBodyPose() {
      if (disposed || current || take?.playing) return false;
      sourceMode = 'camera';
      show(beforeStart(), false);
      sourceSelect.value = sourceMode;
      choose('bodyPose', true);
      refreshCameras();
      startButton.focus({preventScroll:true});
      return true;
    },
    open() {
      if (disposed) return;
      if (current) return;
      show(beforeStart(), false);
      if (isBodySelection(limb)) choose(lastLimbChoice, true);
      refreshCameras();
      select.focus({ preventScroll: true });
    },
    openPointView(replay=false) {
      if(disposed||take?.playing)return false;
      if(current)return sourceMode!=='stills' && pointView.open(replay);
      if(sourceMode==='stills')sourceMode='camera';
      show(beforeStart(),false);sourceSelect.value=sourceMode;refreshCameras();return pointView.open(replay);
    },
    openPersonalHand(side) {
      if (disposed || current || take?.playing || !['leftHand','rightHand','bothHands'].includes(side)) return false;
      if (sourceMode === 'stills') sourceMode = 'camera';
      show(beforeStart(), false);
      sourceSelect.value = sourceMode;
      choose(side, true);
      personalHand.source(sourceMode, side);
      personalHand.begin();
      refreshCameras();
      startButton.focus({preventScroll:true});
      return true;
    },
    latestPersonalReplay(side, kind) {
      if (!personalHand) throw Error('Complete a hand forecast in the camera or local video first.');
      return personalHand.replay(side, kind);
    },
    openGlovePractice(target) {
      if (disposed || current || take?.playing) return false;
      if (sourceMode === 'stills') sourceMode='camera';
      const side=target.side??'rightHand';if(!['leftHand','rightHand'].includes(side))return false;
      show(beforeStart(),false);sourceSelect.value=sourceMode;choose(side,true);
      beginGlovePractice(target);refreshCameras();startButton.focus({preventScroll:true});return true;
    },
    openHandCue(side) {
      if (disposed || current || take?.playing || !['leftHand','rightHand','bothHands'].includes(side)) return false;
      if (sourceMode === 'stills') sourceMode='camera';
      show(beforeStart(),false);sourceSelect.value=sourceMode;choose(side,true);
      cuePractice.begin();refreshCameras();startButton.focus({preventScroll:true});return true;
    },
    close,
    keepCameraTakeForCommand() {
      return current?.kind === 'camera' && Boolean(take?.keepRecording());
    },
    toggle() { return current ? stop() : startSelected(); },
    stop, choose, get active() { return !!current || !!take?.playing; },
    get visible() { return panel?.hidden === false; },
    get setupHidden() { return setupHidden; },
    get hasTake() { return !!take?.hasTake; },
    get savedTakeName() { return take?.latest?.name; },
    get latestTake() { return take?.latest; },
    saveTake(movement, source) {
      if (disposed || current || !Object.hasOwn(trackingChoices, movement?.limb)) return false;
      if (!take) {
        show(beforeStart(), false);
        panel.hidden = true;
      }
      take.save(movement, choices[movement.limb].name, source);
      return true;
    },
    canReplayArchive() { return !disposed && !document.hidden && !current && !take?.playing; },
    stopArchive() {
      if (!current && take?.playing) { take.interrupt('Replay stopped.'); returnFocus(); }
    },
    replayTake(target, label, interval) {
      const useCaption = ['recorded-grip', 'recorded-fingers', 'movement-cue'].includes(target?.kind) && (!panel || panel.hidden);
      if (prepareReplay(Boolean(target))) {
        if (useCaption) panel.hidden = true;
        take.play(target, label, interval);
      }
    },
    replayTakes(steps) {
      if (prepareReplay(steps.length > 0)) take.playSteps(steps);
    },
    setPlayable(value) { take?.setPlayable(value); },
    dispose() {
      disposed = true;
      forget();
      pointView?.dispose();personalHand?.dispose();
      navigator.mediaDevices?.removeEventListener?.('devicechange', refreshCameras);
      window.removeEventListener('blur', stopUnfocusedCamera);
      window.removeEventListener('pagehide', forget);
      document.removeEventListener('visibilitychange', onVisibilityChange);
      panel?.remove();
    }
  };
}
