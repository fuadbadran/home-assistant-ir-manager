import js from '@eslint/js';
import globals from 'globals';

export default [
  {
    files: ['custom_components/daikin_ir_manager/frontend/remote-card.js'],
    ...js.configs.recommended,
    languageOptions: {
      ecmaVersion: 'latest',
      sourceType: 'script',
      globals: globals.browser,
    },
  },
  {
    files: ['tests/fan_labels.mjs'],
    ...js.configs.recommended,
    languageOptions: {
      ecmaVersion: 'latest',
      sourceType: 'module',
      globals: globals.node,
    },
  },
];
