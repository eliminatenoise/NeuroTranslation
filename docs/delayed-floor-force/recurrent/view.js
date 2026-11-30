(() => {
  'use strict';

  const byId = id => document.getElementById(id);
  const model = globalThis.NeuroTranslateForce;
  const blend = globalThis.NeuroTranslateForceBlend;
  const recurrent = globalThis.NeuroTranslateRecurrentForce;
  const examples = globalThis.NeuroTranslateForceExamples;
  const recurrentSource = byId('recurrent-source');
  let mixedRecurrent;
  if (typeof model?.predict !== 'function' || typeof blend !== 'function' || typeof recurrent?.predict !== 'function' || !Array.isArray(examples) || !examples.length) {
    byId('load-error').hidden = false;
    return;
  }

  const elements = {
    recorded: byId('recorded'),
    own: byId('own'),
    select: byId('example'),
    form: byId('input-form'),
    fields: byId('force-fields'),
    inputGroup: byId('owner-inputs'),
    exampleGroup: byId('case-row'),
    canvas: byId('force-chart'),
    table: byId('force-table'),
    sampleSource: byId('sample-source'),
    measurement: byId('measurement'),
    measuredValue: byId('measured-value'),
    reveal: byId('reveal'),
    status: byId('forecast-status'),
    method: byId('forecast-method'),
    recurrentMethod: byId('recurrent-method'),
    blendValue: byId('blend-value'),
  };
  const outputs = [
    {key:'forecast_N_s', value:byId('forecast-value'), error:byId('forecast-error')},
    {key:'recurrent_N_s', value:byId('recurrent-value'), error:byId('recurrent-error')},
    {key:'hold_N_s', value:byId('hold-value'), error:byId('hold-error')},
    {key:'trend_N_s', value:byId('trend-value'), error:byId('trend-error')},
  ];
  const methods = {
    recent_trend: 'Recent trend',
    hold_steady: 'Hold steady',
    mixed_activity: 'Mixed-activity model',
  };
  const bounds = Array.from({length:9}, (_, index) => -160 + 20*index);
  const intervals = bounds.slice(0,8).map((start,index) => start+' to '+bounds[index+1]+' ms');
  const state = {recorded:true, revealed:false, customStarted:false, chart:null, result:null};
  const forceLimit = 3.4028234663852886e38;
  const formatter = new Intl.NumberFormat('en', {maximumFractionDigits:2});
  const format = value => Math.abs(value)>=100000 ? value.toExponential(2) : formatter.format(value);
  const inputRows = [];
  const tableRows = [];
  const activeExample = () => examples.find(entry => entry.id===elements.select.value);
  const gap = () => Number(elements.form.elements.gap.value);

  for (const entry of examples) elements.select.add(new Option(entry.label,entry.id));
  intervals.forEach((time,index) => {
    const label = document.createElement('label');
    label.className = 'force-field';
    label.textContent = time;
    const input = document.createElement('input');
    input.type = 'number';
    input.step = 'any';
    input.required = true;
    input.autocomplete = 'off';
    input.setAttribute('aria-label', 'Force from '+time+' relative to forecast. Slot '+(index+1));
    label.append(input);
    elements.fields.append(label);
    inputRows.push({input,saved:''});

    const row = document.createElement('tr');
    const timeCell = document.createElement('th');
    const value = document.createElement('td');
    timeCell.scope = 'row';
    timeCell.textContent = time;
    row.append(timeCell,value);
    elements.table.append(row);
    tableRows.push(value);
  });

  function updateFields() {
    inputRows.forEach(({input},index) => {
      const hidden = gap()===80 && index>=4;
      const disabled = state.recorded || hidden;
      if (disabled && !input.disabled) {
        inputRows[index].saved = input.value;
        input.value = '';
      } else if (!disabled && input.disabled) {
        input.value = inputRows[index].saved;
      }
      input.disabled = disabled;
      input.placeholder = hidden ? 'Hidden' : '';
    });
  }

  function inputs() {
    const measured = state.recorded ? activeExample().force_N : null;
    return inputRows.map(({input}, index) => {
      if (gap()===80 && index>=4) return null;
      if (measured) return measured[index];
      const number = input.valueAsNumber;
      return Number.isFinite(number) && Math.abs(number)<=forceLimit ? number : null;
    });
  }

  function drawChart() {
    const picture = state.chart;
    if (!picture) return;
    const {values,missing} = picture;
    const canvas = elements.canvas;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    const scale = Math.min(2,window.devicePixelRatio || 1);
    const pxWidth = Math.round(width*scale);
    const pxHeight = Math.round(height*scale);
    if (canvas.width!==pxWidth || canvas.height!==pxHeight) {
      canvas.width=pxWidth;
      canvas.height=pxHeight;
    }
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(scale,0,0,scale,0,0);
    ctx.clearRect(0,0,width,height);

    const left = width>440 ? 55 : 44;
    const right = width-14;
    const top = 19;
    const bottom = height-27;
    const span = (right-left)/8;
    const visible = values.filter(Number.isFinite);
    const low = Math.min(0,...visible);
    const high = Math.max(1,...visible);
    const y = value => bottom-(value-low)/(high-low)*(bottom-top);
    const yZero = y(0);
    ctx.font = '11px system-ui, sans-serif';
    ctx.fillStyle = '#4b6258';
    const labels = [...new Set([low,0,high,(high+Math.max(0,low))/2])].sort((a,b)=>a-b);
    ctx.textAlign = 'right';
    for (const value of labels) {
      const row = y(value);
      if (value<0 && yZero-row<10 && row-yZero<10) continue;
      ctx.strokeStyle = value===0 ? '#92a79a' : '#dde5dc';
      ctx.beginPath();
      ctx.moveTo(left,row);
      ctx.lineTo(right,row);
      ctx.stroke();
      ctx.fillText(format(value),left-5,row+3);
    }
    if (missing) {
      const boundary = left+4*span;
      ctx.fillStyle = '#e2e8e1';
      ctx.fillRect(boundary,top,right-boundary,bottom-top);
      ctx.strokeStyle = '#829588';
      ctx.setLineDash([4,4]);
      ctx.beginPath();
      ctx.moveTo(boundary,top);
      ctx.lineTo(boundary,bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = '#4b6258';
      ctx.textAlign = 'center';
      ctx.fillText('80 ms hidden',(boundary+right)/2,top+14);
    }
    values.forEach((value,index) => {
      if (!Number.isFinite(value)) return;
      const endpoint = y(value);
      ctx.fillStyle = '#2b876b';
      ctx.fillRect(left+(index+.16)*span,Math.min(yZero,endpoint),span*.68,Math.max(1,Math.abs(endpoint-yZero)));
    });
    ctx.fillStyle = '#4b6258';
    ctx.textAlign = 'center';
    for (const index of [0,2,4,6,8]) ctx.fillText(String(bounds[index]),left+index*span,bottom+16);
    ctx.textAlign = 'right';
    ctx.fillText('ms',right,bottom+26);
  }

  function displayInputs(values) {
    const missing = gap()===80;
    state.chart = {values,missing};
    tableRows.forEach((cell,index) => {
      const value = values[index];
      cell.textContent = Number.isFinite(value) ? format(value) : missing && index>=4 ? 'Hidden' : 'Missing';
    });
    if (state.recorded) {
      const entry = activeExample();
      elements.sampleSource.textContent = entry.file+' · Plate '+entry.plate+' · Forecast starts at '+format(entry.start_ms/1000)+' s';
    } else {
      elements.sampleSource.textContent = '';
    }
    drawChart();
  }

  function showMeasurement() {
    elements.measurement.hidden = !state.recorded;
    elements.reveal.disabled = !state.result;
    const display = state.recorded && state.revealed && state.result;
    const trueValue = display ? activeExample().impulse_N_s : null;
    elements.measuredValue.textContent = display ? format(trueValue)+' N·s' : 'Hidden';
    elements.reveal.textContent = display ? 'Hide measured impulse' : 'Reveal measured impulse';
    elements.reveal.setAttribute('aria-pressed',String(Boolean(display)));
    for (const item of outputs) {
      const available = display && Number.isFinite(state.result[item.key]);
      item.error.hidden = !available;
      item.error.textContent = available ? 'Error '+format(Math.abs(state.result[item.key]-trueValue))+' N·s' : '';
    }
  }

  function displayResult(result,message) {
    state.result = result;
    const blendValue = result ? format(blend(result)) : '—';
    for (const item of outputs) item.value.textContent = Number.isFinite(result?.[item.key]) ? format(result[item.key]) : '—';
    elements.blendValue.textContent = blendValue;
    elements.method.textContent = result ? methods[result.method] : '';
    elements.recurrentMethod.textContent = result?.recurrentDescription || '';
    elements.status.textContent = result ? message+' '+result.recurrentDescription : message;
    showMeasurement();
  }

  function forecast() {
    const values = inputs();
    displayInputs(values);
    try {
      if (values.slice(0,gap()===80 ? 4 : 8).some(value=>value===null)) {
        throw new TypeError('Enter a finite number for each visible reading.');
      }
      const result = model.predict({force_N:values});
      if (!methods[result.method] || outputs.some(item=>item.key !== 'recurrent_N_s' && !Number.isFinite(result[item.key]))) {
        throw new Error('The forecast could not be calculated from those readings.');
      }
      const status = result.method === 'mixed_activity'
        ? 'The latest available reading is at least 20 N. The switch uses the trained model.'
        : result.method === 'hold_steady'
        ? 'The latest available reading is below 20 N. The switch holds it steady.'
        : 'All eight readings are available. The switch uses their recent trend.';
      const active = recurrentSource.value === 'mixed'
        ? (mixedRecurrent ??= recurrent.create(globalThis.NeuroTranslateMixedRecurrentForceWeights))
        : recurrent;
      const selected = active.supportsGap(gap()) ? active.predict({force_N:values}) : null;
      result.recurrent_N_s = selected?.forecast_N_s;
      result.recurrentDescription = selected
        ? (selected.method === 'hold_steady' ? 'The latest reading is below 20 N. Hold steady.'
           : 'Repeats the calculation '+selected.passes+' times.')
        : 'The current recurrent model uses '+(recurrent.supportsGap(0) ? 'all eight readings.' : 'the last 80 ms missing.');
      displayResult(result,status);
    } catch (error) {
      displayResult(null,error instanceof Error ? error.message : 'The readings could not be used.');
    }
  }

  function chooseSource(recorded) {
    if (state.recorded===recorded) return;
    state.recorded=recorded;
    state.revealed=false;
    if (!recorded && !state.customStarted) {
      inputRows.forEach(({input},index) => {
        inputRows[index].saved=String(activeExample().force_N[index]);
      });
      state.customStarted=true;
    }
    elements.recorded.setAttribute('aria-pressed',String(recorded));
    elements.own.setAttribute('aria-pressed',String(!recorded));
    elements.inputGroup.hidden=recorded;
    elements.exampleGroup.hidden=!recorded;
    updateFields();
    forecast();
  }

  recurrentSource.addEventListener('change',forecast);
  elements.recorded.addEventListener('click',()=>chooseSource(true));
  elements.own.addEventListener('click',()=>chooseSource(false));
  elements.select.addEventListener('change',()=>{
    state.revealed=false;
    forecast();
  });
  elements.form.querySelectorAll('input[name="gap"]').forEach(input=>{
    input.addEventListener('change',()=>{
      updateFields();
      forecast();
    });
  });
  elements.fields.addEventListener('input',()=>{
    if (state.recorded) return;
    displayInputs(inputs());
    displayResult(null,'Run the forecast to use the edited readings.');
  });
  elements.form.addEventListener('submit',event=>{
    event.preventDefault();
    forecast();
  });
  elements.reveal.addEventListener('click',()=>{
    if (!state.recorded || !state.result) return;
    state.revealed=!state.revealed;
    showMeasurement();
  });

  byId('workspace').hidden=false;
  if (!recurrent.supportsGap(gap()) && recurrent.supportsGap(0)) {
    elements.form.querySelector('input[name="gap"][value="0"]').checked=true;
  }
  updateFields();
  if (typeof ResizeObserver === 'function') new ResizeObserver(drawChart).observe(elements.canvas);
  else window.addEventListener('resize',drawChart);
  forecast();
})();
