import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const source = fs.readFileSync(
  new URL('../custom_components/daikin_ir_manager/frontend/remote-card.js', import.meta.url),
  'utf8',
);
const { fanLabel, fanOptions } = vm.runInNewContext(source + '\n;({fanLabel,fanOptions});', {
  HTMLElement: class {},
  customElements: { get() {}, define() {} },
  window: { customCards: [] },
});
const equal = (actual, expected) => assert.equal(JSON.stringify(actual), JSON.stringify(expected));
equal(fanOptions(['high', 'auto', 'low', 'mid']), [
  { value: 'auto', label: 'Auto' },
  { value: 'low', label: 'Low' },
  { value: 'mid', label: 'Medium' },
  { value: 'high', label: 'High' },
]);
equal(
  fanOptions(['auto', '1', '2', '3']).map((x) => x.label),
  ['Auto', 'Low', 'Medium', 'High'],
);
equal(
  fanOptions(['level1', 'level2', 'level3', 'level4', 'level5']).map((x) => x.label),
  ['Low', 'Medium-low', 'Medium', 'Medium-high', 'High'],
);
equal(
  fanOptions(['High', 'Low', 'Quiet', 'Turbo']).map((x) => x.value),
  ['Quiet', 'Low', 'High', 'Turbo'],
);
assert.equal(
  fanLabel('0', ['0', '1', '2']),
  'Speed 0',
  'An unspecified zero speed must not be invented as Auto',
);
assert.equal(fanLabel('HDA', ['HDA', 'auto']), 'HDA');
console.log('PASS: friendly fan labels and ordering preserve exact IR fan keys');
