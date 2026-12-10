#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
try{
  require('../model-data.js');require('../inference.js');require('./blend-data.js');require('./blend.js');
  const [input,condition='ordinary']=process.argv.slice(2);
  if(!input)throw Error('Usage: node blend/predict.cjs window.json [ordinary|scrambled|correctly_labelled|calibrated_rate|calibrated_rate_body]');
  const window=JSON.parse(fs.readFileSync(input,'utf8'));
  console.log(JSON.stringify(Area2Blend.forecast(window,{condition})));
}catch(error){console.error(error.message);process.exitCode=1;}
