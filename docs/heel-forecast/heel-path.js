(() => {
  "use strict";

  const colors = {
    background: "#101f1c", grid: "#29443b", axis: "#91a69a", past: "#d1dfd4",
    measured: "#e6f1df", linear: "#ffd38c", compact: "#83e7bb",
  };

  function attach(canvas, controls) {
    let pose, scene, drag;
    let panning = false;
    const ctx = canvas.getContext("2d");

    function paint() {
      if (!scene || !ctx) return;
      const { width, height } = canvas.getBoundingClientRect();
      if (!width || !height) return;
      const density = window.devicePixelRatio || 1;
      const nativeWidth = Math.round(width * density), nativeHeight = Math.round(height * density);
      if (canvas.width !== nativeWidth || canvas.height !== nativeHeight) {
        canvas.width = nativeWidth;
        canvas.height = nativeHeight;
      }
      ctx.setTransform(density, 0, 0, density, 0, 0);
      ctx.fillStyle = colors.background;
      ctx.fillRect(0, 0, width, height);

      const origin = scene.past.at(-1);
      const relative = p => p.map((value, i) => value - origin[i]);
      const past = scene.past.map(relative);
      const linear = relative(scene.linear), compact = relative(scene.compact);
      const extent = Math.max(60, ...[...past, linear, compact].map(point => Math.hypot(...point)));
      const scale = Math.min(width, height) * .39 / extent * pose.zoom;
      const cy = Math.cos(pose.yaw), sy = Math.sin(pose.yaw);
      const cp = Math.cos(pose.pitch), sp = Math.sin(pose.pitch);
      function project([x, y, z]) {
        const sideways = x * cy - y * sy;
        const depth = x * sy + y * cy;
        return [width / 2 + pose.x + sideways * scale, height / 2 + pose.y - (z * cp + depth * sp) * scale];
      }

      function line(points, color, weight, dash = []) {
        ctx.strokeStyle = color;
        ctx.lineWidth = weight;
        ctx.lineJoin = "round";
        ctx.lineCap = "round";
        ctx.setLineDash(dash);
        ctx.beginPath();
        points.forEach((point, i) => {
          const [x, y] = project(point);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.stroke();
        ctx.setLineDash([]);
      }

      function marker(point, color, shape) {
        const [x, y] = project(point);
        ctx.fillStyle = color;
        ctx.strokeStyle = colors.background;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        if (shape === "circle") {
          ctx.arc(x, y, 5, 0, 2 * Math.PI);
        } else if (shape === "diamond") {
          ctx.moveTo(x, y - 7);
          ctx.lineTo(x + 7, y);
          ctx.lineTo(x, y + 7);
          ctx.lineTo(x - 7, y);
          ctx.closePath();
        } else {
          ctx.rect(x - 5, y - 5, 10, 10);
        }
        ctx.fill();
        ctx.stroke();
      }

      const grid = extent < 100 ? 25 : extent < 230 ? 50 : 100;
      const limit = 3 * grid;
      for (let tick = -limit; tick <= limit; tick += grid) {
        line([[tick, -limit, 0], [tick, limit, 0]], colors.grid, 1);
        line([[-limit, tick, 0], [limit, tick, 0]], colors.grid, 1);
      }
      ctx.font = "12px system-ui, sans-serif";
      ctx.textBaseline = "middle";
      for (const [point, label] of [[[limit, 0, 0], "X"], [[0, limit, 0], "Y"], [[0, 0, limit], "Up"]]) {
        line([[0, 0, 0], point], colors.axis, 1);
        const [x, y] = project(point);
        ctx.fillStyle = colors.axis;
        ctx.fillText(label, x + 5, y - 7);
      }

      line(past, colors.past, 2.7);
      if (scene.actual) {
        const future = scene.actual.map(relative);
        line([[0, 0, 0], ...future], colors.measured, 2.2, [4, 4]);
        marker(future.at(-1), colors.measured, "square");
      }
      marker(linear, colors.linear, "circle");
      marker(compact, colors.compact, "diamond");
      ctx.fillStyle = colors.past;
      const [startX, startY] = project([0, 0, 0]);
      ctx.beginPath();
      ctx.arc(startX, startY, 2.5, 0, 2 * Math.PI);
      ctx.fill();
      ctx.textAlign = "right";
      ctx.fillText("Start", startX - 6, startY + 13);
      ctx.textAlign = "left";
      ctx.fillStyle = colors.axis;
      ctx.fillText(`${grid} mm grid`, 12, height - 13);
    }

    function reset() {
      pose = { yaw: -.67, pitch: .42, zoom: 1, x: 0, y: 0 };
      paint();
    }

    function zoom(factor) {
      pose.zoom = Math.max(.45, Math.min(3.5, pose.zoom * factor));
      paint();
    }

    function move(dx, dy, pan) {
      if (pan) {
        const { width, height } = canvas.getBoundingClientRect();
        pose.x = Math.max(-width, Math.min(width, pose.x + dx));
        pose.y = Math.max(-height, Math.min(height, pose.y + dy));
      } else {
        pose.yaw += dx * .012;
        pose.pitch = Math.max(-1.48, Math.min(1.48, pose.pitch + dy * .012));
      }
      paint();
    }

    controls.pan.addEventListener("click", () => {
      panning = !panning;
      controls.pan.setAttribute("aria-pressed", String(panning));
      canvas.classList.toggle("panning", panning);
    });
    controls.zoomIn.addEventListener("click", () => zoom(1.25));
    controls.zoomOut.addEventListener("click", () => zoom(.8));
    controls.reset.addEventListener("click", reset);

    canvas.addEventListener("pointerdown", event => {
      if (drag || event.button !== 0) return;
      drag = { id: event.pointerId, x: event.clientX, y: event.clientY, pan: panning || event.shiftKey };
      canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener("pointermove", event => {
      if (drag?.id !== event.pointerId) return;
      move(event.clientX - drag.x, event.clientY - drag.y, drag.pan);
      drag.x = event.clientX;
      drag.y = event.clientY;
    });
    for (const name of ["pointerup", "pointercancel", "lostpointercapture"]) {
      canvas.addEventListener(name, event => { if (drag?.id === event.pointerId) drag = null; });
    }
    const arrows = { ArrowLeft: [-12, 0], ArrowRight: [12, 0], ArrowUp: [0, -12], ArrowDown: [0, 12] };
    canvas.addEventListener("keydown", event => {
      if (arrows[event.key]) move(...arrows[event.key], panning || event.shiftKey);
      else if (event.key === "+" || event.key === "=") zoom(1.25);
      else if (event.key === "-") zoom(.8);
      else if (event.key === "Home") reset();
      else return;
      event.preventDefault();
    });

    reset();
    new ResizeObserver(paint).observe(canvas);
    return value => { scene = value; paint(); };
  }

  globalThis.HeelPath = { attach };
})();
