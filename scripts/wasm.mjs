import { execFileSync } from 'node:child_process'
import { notices } from './notices.mjs'
import { existsSync, mkdirSync, copyFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'

const local = resolve('.local/bin/wasm-bindgen' + (process.platform === 'win32' ? '.exe' : ''))
const bindgen = existsSync(local) ? local : 'wasm-bindgen'
execFileSync(
  'cargo',
  ['build', '--locked', '--release', '-p', 'logveil-wasm', '--target', 'wasm32-unknown-unknown'],
  { stdio: 'inherit' },
)
const binary = join(
  process.env.CARGO_TARGET_DIR ?? 'target',
  'wasm32-unknown-unknown/release/logveil_wasm.wasm',
)
execFileSync(
  bindgen,
  ['--target', 'web', '--out-dir', 'apps/web/src/engine', '--out-name', 'logveil', binary],
  { stdio: 'inherit' },
)

// Each integration ships a local module and never downloads executable code.
const webEngine = 'apps/web/src/engine'
copyFileSync(join(webEngine, 'logveil.js'), join(webEngine, 'binding.js'))
copyFileSync('packages/wasm/bridge.mjs', join(webEngine, 'logveil.js'))
const notice = notices('wasm')
for (const folder of ['packages/wasm', 'integrations/action', 'extensions/vscode']) {
  writeFileSync(join(folder, 'THIRD-PARTY.txt'), notice)
  if (folder !== 'extensions/vscode') copyFileSync('LICENSE', join(folder, 'LICENSE'))
  const dest = join(folder, 'engine')
  mkdirSync(dest, { recursive: true })
  for (const name of [
    'logveil.js',
    'binding.js',
    'logveil.d.ts',
    'logveil_bg.wasm',
    'logveil_bg.wasm.d.ts',
  ]) {
    copyFileSync(join('apps/web/src/engine', name), join(dest, name))
  }
}
