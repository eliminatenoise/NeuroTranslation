(() => {
  "use strict";
  const source = globalThis.heelForecastStudy;
  const models = HeelForecast.load(source);
  const byId = name => document.getElementById(name);
  const stiffness = byId("stiffness"), speed = byId("speed"), heel = byId("heel"), inputs = byId("observations");
  const issue = byId("issue"), fit = byId("fit"), reveal = byId("reveal"), canvas = byId("height");
  const status = byId("stage-status");
  const digits = value => value.toFixed(2);
  let showing = false;
  let queued = null;
  let current;
  let pathMode = false;
  const pathCanvas = byId("heel-path");
  const drawPath = HeelPath.attach(pathCanvas, {
    pan: byId("pan-path"), zoomIn: byId("zoom-path-in"), zoomOut: byId("zoom-path-out"), reset: byId("reset-path"),
  });
  if (location.protocol === "file:") byId("offline-download").hidden = true;

  function selectedCycle() {
    return source.cycles.find(item => item.stiffness === Number(stiffness.value) && item.speed === Number(speed.value));
  }

  function syncAddress(atMethods) {
    const state = new URLSearchParams({
      stiffness: stiffness.value, speed: speed.value, heel: heel.value, inputs: inputs.value,
      fit: fit.value, issue: issue.value, reveal: showing ? "1" : "0",
    });
    if (pathMode) state.set("view", "path");
    const methods = new URLSearchParams(state);
    methods.set("section", "methods");
    byId("methods-link").hash = methods.toString();
    const hash = "#" + (atMethods ? methods : state).toString();
    if (location.hash !== hash) history.replaceState(null, "", hash);
    byId("other").hash = hash;
  }

  function setAddress() {
    const params = new URLSearchParams(location.hash.slice(1));
    for (const [key, select] of [["stiffness", stiffness], ["speed", speed], ["heel", heel], ["inputs", inputs], ["fit", fit]]) {
      const value = params.get(key);
      if ([...select.options].some(option => option.value === value)) select.value = value;
    }
    const cycle = selectedCycle();
    issue.max = String(cycle.rows.length - 11);
    const wanted = params.get("issue");
    issue.value = wanted !== null && /^\d{1,3}$/.test(wanted) ? wanted : String(Math.floor(cycle.rows.length * .38));
    showing = params.get("reveal") === "1";
    pathMode = params.get("view") === "path";
    const atMethods = location.hash === "#methods" || params.get("section") === "methods";
    update(atMethods);
    if (atMethods) showMethods();
  }

  function chart(data) {
    const box = canvas.getBoundingClientRect();
    if (!box.width || !box.height) return;
    const density = window.devicePixelRatio || 1;
    const nativeWidth = Math.round(box.width * density), nativeHeight = Math.round(box.height * density);
    if (canvas.width !== nativeWidth || canvas.height !== nativeHeight) {
      canvas.width = nativeWidth;
      canvas.height = nativeHeight;
    }
    const ctx = canvas.getContext("2d");
    const width = box.width, height = box.height;
    ctx.setTransform(density, 0, 0, density, 0, 0);
    ctx.fillStyle = "#101f1c";
    ctx.fillRect(0, 0, width, height);
    const lows = data.past.map(item => item[1]);
    const future = showing ? data.actual.map(item => item[1]) : [];
    const series = [...lows, data.linear, data.compact, ...future];
    const minimum = Math.min(...series), maximum = Math.max(...series), spread = Math.max(12, maximum - minimum);
    const bottom = minimum - spread * .14, top = Math.max(maximum, minimum + spread) + spread * .14;
    const left = 48, right = width - 20, upper = 26, lower = height - 32;
    const x = t => left + (t + 150) / 250 * (right - left);
    const y = value => lower - (value - bottom) / (top - bottom) * (lower - upper);
    ctx.font = "12px system-ui, sans-serif";
    ctx.textBaseline = "middle";
    for (let mark = 0; mark < 4; mark++) {
      const value = bottom + (top - bottom) * mark / 3;
      ctx.strokeStyle = "#39554b";
      ctx.beginPath();
      ctx.moveTo(left, y(value));
      ctx.lineTo(right, y(value));
      ctx.stroke();
      ctx.fillStyle = "#d3dfd7";
      ctx.textAlign = "right";
      ctx.fillText(Math.round(value), left - 8, y(value));
    }
    ctx.fillStyle = "#d3dfd7";
    for (const [time, label, align] of [[-150, "−150 ms", "left"], [0, "Start", "center"], [100, "+100 ms", "right"]]) {
      ctx.textAlign = align;
      ctx.fillText(label, x(time), height - 14);
    }
    ctx.strokeStyle = "#59796b";
    ctx.setLineDash([2, 5]);
    ctx.beginPath();
    ctx.moveTo(x(0), upper);
    ctx.lineTo(x(0), lower);
    ctx.stroke();
    function line(points, color, pattern) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.setLineDash(pattern);
      ctx.beginPath();
      for (const [i, [t, value]] of points.entries()) {
        if (i === 0) ctx.moveTo(x(t), y(value));
        else ctx.lineTo(x(t), y(value));
      }
      ctx.stroke();
      ctx.setLineDash([]);
    }
    function marker(value, color, diamond) {
      const px = x(100), py = y(value);
      ctx.fillStyle = color;
      ctx.beginPath();
      if (diamond) {
        ctx.moveTo(px, py - 5);
        ctx.lineTo(px + 5, py);
        ctx.lineTo(px, py + 5);
        ctx.lineTo(px - 5, py);
        ctx.closePath();
      } else ctx.arc(px, py, 3.7, 0, 2 * Math.PI);
      ctx.fill();
    }
    ctx.textAlign = "left";
    ctx.fillStyle = "#d3dfd7";
    ctx.fillText("mm", 13, 11);
    line(data.past, "#d1dfd4", []);
    const anchor = data.past.at(-1);
    line([anchor, [100, data.linear]], "#ffd38c", [3, 6]);
    line([anchor, [100, data.compact]], "#83e7bb", [10, 6]);
    marker(data.linear, "#ffd38c", false);
    marker(data.compact, "#83e7bb", true);
    if (showing) {
      line([anchor, ...data.actual], "#e6f1df", []);
      ctx.strokeStyle = "#e6f1df";
      ctx.strokeRect(x(100) - 4, y(data.actual.at(-1)[1]) - 4, 8, 8);
    }
  }

  function applyView() {
    byId("view-height").setAttribute("aria-pressed", String(!pathMode));
    byId("view-path").setAttribute("aria-pressed", String(pathMode));
    byId("path-view").hidden = !pathMode;
    byId("chart-note").hidden = pathMode;
    canvas.hidden = pathMode;
    document.querySelector(".plot-legend").classList.toggle("path-legend", pathMode);
    for (const cell of document.querySelectorAll("[data-path-error]")) cell.hidden = !pathMode;
  }

  function showMethods() {
    const title = byId("methods-title");
    title.focus({preventScroll: true});
    title.scrollIntoView();
  }

  function update(atMethods = false) {
    applyView();
    const cycle = selectedCycle();
    issue.max = String(cycle.rows.length - 11);
    const i = Number(issue.value), component = Number(heel.value) * 3 + 2;
    const observedColumn = component + 1;
    const take = HeelForecast.fromCycle(cycle, i, inputs.value === "clearance");
    const forecasts = HeelForecast.predict(models, take.history, take.speed, take.clearance, fit.value);
    const measured = cycle.rows[i + 10][observedColumn];
    const linear = forecasts.baseline[component], compact = forecasts.compact[component];
    const time = row => Math.round((row[0] - cycle.rows[i][0]) * 1000);
    const trace = row => [time(row), row[observedColumn]];
    current = {
      past: cycle.rows.slice(i - 15, i + 1).map(trace), actual: cycle.rows.slice(i + 1, i + 11).map(trace),
      linear, compact,
    };
    byId("clock").textContent = cycle.rows[i][0].toFixed(2) + " s";
    byId("linear-value").textContent = digits(linear);
    byId("compact-value").textContent = digits(compact);
    byId("measurement").textContent = showing ? digits(measured) : "Hidden";
    byId("linear-error").textContent = showing ? digits(Math.abs(linear - measured)) : "—";
    byId("compact-error").textContent = showing ? digits(Math.abs(compact - measured)) : "—";
    reveal.textContent = showing ? "Hide measured heel" : "Reveal measured heel";
    reveal.setAttribute("aria-pressed", String(showing));
    status.textContent = showing
      ? "At " + cycle.rows[i + 10][0].toFixed(2) + " s the measured heel height was " + digits(measured) + " mm."
      : "Recorded example from one separate person. Select Reveal measured heel to score this forecast.";
    canvas.setAttribute("aria-label", showing
      ? "Recorded heel height " + digits(measured) + " millimetres, linear forecast " + digits(linear) +
        " millimetres, compact forecast " + digits(compact) + " millimetres."
      : "Recorded heel history with linear and compact forecasts. The later measurement is hidden.");
    const positionColumn = component - 1;
    const position = row => row.slice(positionColumn, positionColumn + 3);
    const measuredPosition = position(cycle.rows[i + 10]);
    const distance = target => Math.hypot(...target.map((point, axis) => point - measuredPosition[axis]));
    const path = {
      past: cycle.rows.slice(i - 15, i + 1).map(position),
      actual: showing ? cycle.rows.slice(i + 1, i + 11).map(position) : null,
      linear: forecasts.baseline.slice(component - 2, component + 1),
      compact: forecasts.compact.slice(component - 2, component + 1),
    };
    byId("linear-path-error").textContent = showing ? digits(distance(path.linear)) : "—";
    byId("compact-path-error").textContent = showing ? digits(distance(path.compact)) : "—";
    pathCanvas.setAttribute("aria-label", showing ? "3D path with the measured and forecast heel positions after 100 milliseconds."
      : "3D path with both forecasts. The later measurement is hidden.");
    if (pathMode) drawPath(path);
    else chart(current);
    syncAddress(atMethods);
    document.body.dataset.ready = "1";
  }

  for (const control of [stiffness, speed, heel, inputs, fit]) control.addEventListener("change", () => {
    showing = false;
    update();
  });
  issue.addEventListener("input", () => {
    showing = false;
    if (queued == null) queued = requestAnimationFrame(() => {
      queued = null;
      update();
    });
  });
  reveal.addEventListener("click", () => {
    showing = !showing;
    update();
  });
  byId("path-view").addEventListener("touchend", event => {
    const button = event.target.closest("button");
    const touch = event.changedTouches[0];
    if (!button || event.touches.length || !touch) return;
    if (!button.contains(document.elementFromPoint(touch.clientX, touch.clientY))) return;
    event.preventDefault();
    button.click();
  }, { passive: false });
  for (const [id, usePath] of [["view-height", false], ["view-path", true]]) {
    byId(id).addEventListener("click", () => {
      if (pathMode === usePath) return;
      pathMode = usePath;
      update();
    });
  }
  const observer = new ResizeObserver(() => { if (current) chart(current); });
  observer.observe(canvas);
  byId("methods-link").addEventListener("click", event => {
    if (event.currentTarget.hash === location.hash && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
      showMethods();
    }
  });
  window.addEventListener("hashchange", setAddress);
  setAddress();
})();
