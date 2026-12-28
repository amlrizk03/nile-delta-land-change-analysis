// Run with node --test test_governorates.cjs after export.
const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const {provinceRanks} = vm.runInNewContext(
  fs.readFileSync('dashboard/governorates.js','utf8')+'\n;({provinceRanks})')
const regions = Object.values(require('./docs/assets/governorates.json'))

test('rank eligible regions by descending value, retain unranked rows',()=>{
 for(const [key,leader] of Object.entries({
  agriculture_loss_km2:'EG-SHR', conversion_pct:'EG-C', agriculture_net_km2:'EG-BH',
  pressure_pct:'EG-C', pressure_km2:'EG-GZ',agriculture_to_built_km2:'EG-SHR',
  built_net_km2_per_year:'EG-SHR'
 })){
  const rows=provinceRanks(regions,key,key.startsWith('pressure')?2022:'1985–2022')
  assert.equal(rows.length,regions.length)
  assert.equal(rows[0].p.id,leader,key)
  assert.ok(rows.find(r=>r.p.id==='EG-SIN').reason)
  rows.slice(1).forEach((r,i)=>assert.ok(r.reason||rows[i].v>=r.v))
 }
})

test('small denominators and missing scores do not outrank valid percentages',()=>{
 const row=(area,v)=>({area_km2:20,pressure:{2022:{eligible_km2:area,pressure_pct:v}}})
 const rows=provinceRanks([row(0,null),row(1,100),row(10,0)],'pressure_pct',2022)
 assert.equal(rows[0].v,0)
 assert.equal(rows.filter(r=>r.reason).length,2)
})
