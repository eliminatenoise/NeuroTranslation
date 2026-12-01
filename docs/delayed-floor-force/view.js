"use strict";

(() => {
  const byId = (id) => document.getElementById(id);
  const methods = [
    { key: "forceOnly", id: "force-only" },
    { key: "fixedBlend", id: "fixed-blend" },
    { key: "adaptiveBlend", id: "adaptive-blend" },
  ];
  const tasks = [
    { value: "level", label: "Level walking", names: ["walking", "level", "levelwalking"] },
    { value: "heel", label: "Heel walking", names: ["heel", "heelwalking"] },
    { value: "toe", label: "Toe walking", names: ["toe", "toewalking"] },
    { value: "step-up", label: "Step up", names: ["stepup", "stairsup", "stairup", "stairascent"] },
    { value: "step-down", label: "Step down", names: ["stepdown", "stairsdown", "stairdown", "stairdescent"] },
  ];
  const names = new Map(tasks.flatMap((task) => task.names.map((name) => [name, task])));
  const identifyTask = (name) => typeof name === "number"
    ? tasks[name]
    : names.get(String(name).toLowerCase().replace(/[^a-z]/g, ""));
  const formatCount = new Intl.NumberFormat("en");
  const formatForce = new Intl.NumberFormat("en", { maximumFractionDigits: 2 });
  const validScores = (scores) => scores && methods.every(({ key }) => Number.isFinite(scores[key]));

  if (location.protocol === "file:") {
    byId("offline-download").textContent = "Download bundle (online)";
  }

  const study = globalThis.FLOOR_FORCE_STUDY;
  const summary = study?.summary;
  const storedExamples = study?.examples;
  const examples = new Map();
  if (Array.isArray(storedExamples)) {
    for (const example of storedExamples) {
      const task = identifyTask(example?.task);
      if (task) examples.set(task.value, example);
    }
  }
  const validExample = (example) =>
    example && Number.isFinite(example.issueMs) && Number.isFinite(example.measuredNs) &&
    Number.isFinite(example.adaptiveShare) && example.adaptiveShare >= 0 && example.adaptiveShare <= 0.5 &&
    Array.isArray(example.forceN) && example.forceN.length === 8 && example.forceN.every(Number.isFinite) &&
    Array.isArray(example.forecasts) && [0, 80].every((gap) =>
      validScores(example.forecasts.find((forecast) => forecast.gapMs === gap)));
  const validSummary =
    summary && Number.isInteger(summary.people) && Number.isInteger(summary.rows) &&
    Number.isInteger(summary.improvedPeople) && validScores(summary.gap0) && validScores(summary.gap80) &&
    summary.gap80.forceOnly > 0 && Array.isArray(summary.tasks) && summary.tasks.length === tasks.length &&
    summary.tasks.every((task) => identifyTask(task?.label) && Number.isInteger(task.people) &&
      Number.isInteger(task.rows) && validScores(task));
  if (!validSummary || !tasks.every((task) => validExample(examples.get(task.value)))) {
    byId("load-error").hidden = false;
    return;
  }

  const taskSelect = byId("example-task");
  const fullForce = byId("gap-0");
  const gapForce = byId("gap-80");
  const reveal = byId("reveal-measured");
  const canvas = byId("force-history");
  const context = canvas.getContext("2d");
  const forceRows = byId("force-readings").tBodies[0];
  let measuredVisible = false;
  let currentExample;
  let currentGap;

  for (const task of tasks) taskSelect.add(new Option(task.label, task.value));

  function addRow(body, heading, values) {
    const row = body.insertRow();
    const label = document.createElement("th");
    label.scope = "row";
    label.textContent = heading;
    row.append(label);
    return values.map((value) => {
      const cell = row.insertCell();
      cell.textContent = value;
      return cell;
    });
  }

  function renderSummary() {
    byId("result-scope").textContent =
      `${formatCount.format(summary.rows)} forecast windows from ${summary.people} people held out from fitting and development.`;
    const reduction = 100 * (1 - summary.gap80.adaptiveBlend / summary.gap80.forceOnly);
    byId("main-finding").textContent =
      `With the 80 ms gap, the adaptive blend cut average error by ${reduction.toFixed(1)}% versus force only. Error fell for ${summary.improvedPeople} of ${summary.people} people and in all five task groups.`;
    const overall = byId("overall-results").tBodies[0];
    addRow(overall, "Last 80 ms missing", methods.map(({ key }) => summary.gap80[key].toFixed(4)));
    addRow(overall, "Up to forecast", methods.map(({ key }) => summary.gap0[key].toFixed(4)));
    const byTask = byId("task-results").tBodies[0];
    for (const task of summary.tasks) {
      addRow(byTask, identifyTask(task.label).label, [
        formatCount.format(task.people),
        formatCount.format(task.rows),
        ...methods.map(({ key }) => task[key].toFixed(4)),
      ]);
    }
  }

  function drawHistory() {
    if (!context || !currentExample) return;
    const { width, height } = canvas.getBoundingClientRect();
    if (width < 90 || height < 80) return;
    const pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * pixelRatio);
    canvas.height = Math.round(height * pixelRatio);
    context.setTransform(canvas.width / width, 0, 0, canvas.height / height, 0, 0);
    context.font = "12px system-ui, sans-serif";
    const visibleBins = 8 - currentGap / 20;
    const availableForce = currentExample.forceN.slice(0, visibleBins);
    const minimum = Math.min(0, ...availableForce);
    const maximum = Math.max(0, ...availableForce);
    const rawStep = (maximum - minimum) / 4 || 1;
    const magnitude = 10 ** Math.floor(Math.log10(rawStep));
    const step = [1, 2, 2.5, 5, 10].find((factor) => factor * magnitude >= rawStep) * magnitude;
    const axisLow = Math.floor(minimum / step);
    const axisHigh = Math.max(axisLow + 1, Math.ceil(maximum / step));
    const axisLabelWidth = Math.max(
      context.measureText(formatForce.format(axisLow * step)).width,
      context.measureText(formatForce.format(axisHigh * step)).width
    );
    const left = Math.max(38, axisLabelWidth + 12);
    const right = width - 14;
    const top = 18;
    const bottom = height - 27;
    const binWidth = (right - left) / 8;
    const y = (force) => bottom - (bottom - top) * (force / step - axisLow) / (axisHigh - axisLow);
    const gapStart = left + binWidth * visibleBins;

    if (currentGap) {
      context.fillStyle = "#eeeae0";
      context.fillRect(gapStart, top, right - gapStart, bottom - top);
      context.save();
      context.beginPath();
      context.rect(gapStart, top, right - gapStart, bottom - top);
      context.clip();
      context.strokeStyle = "#d8cbb2";
      context.beginPath();
      for (let x = gapStart - (bottom - top); x < right; x += 9) {
        context.moveTo(x, bottom);
        context.lineTo(x + bottom - top, top);
      }
      context.stroke();
      context.restore();
    }

    context.textAlign = "right";
    context.textBaseline = "middle";
    for (let tick = axisLow; tick <= axisHigh; tick++) {
      const level = y(tick * step);
      context.strokeStyle = tick === 0 ? "#8ea298" : "#d4dcd4";
      context.beginPath();
      context.moveTo(left, level);
      context.lineTo(right, level);
      context.stroke();
      context.fillStyle = "#4a5d56";
      context.fillText(formatForce.format(tick * step), left - 7, level);
    }
    context.textBaseline = "alphabetic";
    context.fillText("N", left - 7, top - 7);

    context.fillStyle = "#17775e";
    for (let index = 0; index < visibleBins; index++) {
      const force = currentExample.forceN[index];
      const zero = y(0);
      const level = y(force);
      context.fillRect(left + index * binWidth + 2, Math.min(zero, level), binWidth - 4, Math.abs(zero - level));
    }

    if (currentGap) {
      const label = "Missing";
      context.textAlign = "center";
      const center = (right + gapStart) / 2;
      const labelWidth = context.measureText(label).width + 12;
      context.fillStyle = "#eeeae0";
      context.fillRect(center - labelWidth / 2, top + 8, labelWidth, 21);
      context.fillStyle = "#5a472b";
      context.fillText(label, center, top + 23);
    }

    context.fillStyle = "#4a5d56";
    context.textAlign = "center";
    for (const boundary of [0, 2, 4, 6, 8]) {
      const tick = (boundary - 8) * 20;
      const label = tick === 0 ? "0" : `−${-tick}`;
      context.fillText(label, left + boundary * binWidth, bottom + 20);
    }
  }

  function renderMeasurement(forecast) {
    const measured = currentExample.measuredNs;
    const measuredText = `${measured.toFixed(2)} N·s`;
    byId("measured-value").textContent = measuredVisible ? measuredText : "Hidden";
    reveal.textContent = measuredVisible ? "Hide measured impulse" : "Reveal measured impulse";
    for (const method of methods) {
      const error = byId(`${method.id}-error`);
      error.textContent = measuredVisible
        ? `Absolute error ${Math.abs(forecast[method.key] - measured).toFixed(2)} N·s`
        : "";
      error.hidden = !measuredVisible;
    }
    if (measuredVisible) byId("replay-status").textContent = `Measured impulse ${measuredText}.`;
  }

  function renderReplay() {
    currentExample = examples.get(taskSelect.value);
    currentGap = gapForce.checked ? 80 : 0;
    const forecast = currentExample.forecasts.find(({ gapMs }) => gapMs === currentGap);
    const visibleBins = 8 - currentGap / 20;
    const gapText = currentGap ? "Last four readings withheld." : "All eight readings available.";
    byId("history-context").textContent =
      `Forecast at ${currentExample.issueMs} ms after the force recording began. ${gapText}`;
    byId("history-caption").textContent =
      "Each bar is one 20 ms mean. The scale follows the visible readings." +
      (currentGap ? " Stripes mark unavailable force." : "");
    forceRows.replaceChildren();
    currentExample.forceN.forEach((force, index) => {
      const start = 160 - index * 20;
      const stop = start - 20;
      const timeRange = `−${start} to ${stop ? `−${stop}` : "0"}`;
      const available = index < visibleBins;
      const [cell] = addRow(forceRows, timeRange, [available ? formatForce.format(force) : "Unavailable"]);
      if (!available) cell.classList.add("last-unavailable");
    });
    for (const method of methods) {
      byId(`${method.id}-value`).textContent = forecast[method.key].toFixed(2);
    }
    byId("adaptive-weight").textContent = currentGap
      ? `The fixed blend gives the force-and-muscle forecast 50% weight. The adaptive blend gives it ${(currentExample.adaptiveShare * 100).toFixed(1)}% here.`
      : "With full force history, all three use the same force-only estimate.";
    renderMeasurement(forecast);
    drawHistory();
  }

  function changeExample() {
    measuredVisible = false;
    renderReplay();
    byId("replay-status").textContent =
      `${taskSelect.selectedOptions[0].text}. ${currentGap ? "80 ms force gap." : "Full force history."} Measured impulse hidden.`;
  }

  taskSelect.addEventListener("change", changeExample);
  fullForce.addEventListener("change", changeExample);
  gapForce.addEventListener("change", changeExample);
  reveal.addEventListener("click", () => {
    measuredVisible = !measuredVisible;
    renderMeasurement(currentExample.forecasts.find(({ gapMs }) => gapMs === currentGap));
    if (!measuredVisible) byId("replay-status").textContent = "Measured impulse hidden.";
  });
  renderSummary();
  byId("replay").hidden = false;
  byId("results").hidden = false;
  renderReplay();

  if (typeof ResizeObserver === "function") {
    const sizeObserver = new ResizeObserver(drawHistory);
    sizeObserver.observe(canvas);
  } else {
    window.addEventListener("resize", drawHistory);
  }
})();
