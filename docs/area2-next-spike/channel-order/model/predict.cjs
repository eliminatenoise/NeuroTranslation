#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
require('./model-data.js');
require('./inference.js');
try{
  const [inputPath,arm='named_body',condition='ordinary']=process.argv.slice(2);
  if(!inputPath)throw Error('Usage: node predict.cjs input.json [named_body|shared_body] [ordinary|scrambled|correctly_labelled|calibrated_rate|calibrated_rate_body]');
  const window=JSON.parse(fs.readFileSync(inputPath,'utf8'));
  const p=globalThis.Area2Forecast.forecast(window,{arm,condition});
  console.log(JSON.stringify({arm,condition,physicalUnitOrder:p.units,silenceIndex:p.silenceIndex,probability:p.probability,seedProbabilities:p.bySeed}));
}catch(error){console.error(error.message);process.exitCode=1;}
