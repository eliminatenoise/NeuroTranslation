#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');
const checks = JSON.parse(fs.readFileSync(path.join(__dirname, 'resources.json'), 'utf8'));
for (const item of checks.modelFiles) {
  const bytes = fs.readFileSync(path.join(__dirname, 'model', item.name));
  assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), item.sha256, item.name);
}
for (const [name, expected] of Object.entries(checks.optional_blend_files || {})) {
  const bytes = fs.readFileSync(path.join(__dirname, 'model', 'blend', name));
  assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), expected, name);
}
require('./model/model-data.js');
require('./model/inference.js');
const data = globalThis.Area2Data;
for (const row of checks.exampleChecks) {
  const input = data.examples.find(e => e.key === row.key);
  assert.ok(input, row.key);
  const result = globalThis.Area2Forecast.forecast(input.window || input, { arm: 'named_body', condition: 'ordinary' });
  assert.equal(result.probability.length, 50);
  const sum = result.probability.reduce((a, b) => a + b, 0);
  assert.ok(Math.abs(sum - 1) < 1e-5, row.key);
  assert.ok(result.probability.every((x, n) => Math.abs(x - row.probabilities[n]) < 1e-6), row.key);
}
console.log('Verified the portable files and 200 probabilities across four fitting examples.');
