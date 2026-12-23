import { execFileSync } from 'node:child_process'
import { mkdirSync, copyFileSync } from 'node:fs'
import { join } from 'node:path'

execFileSync('cargo', ['build', '--locked', '--release', '-p', 'logveil-node'], {
  stdio: 'inherit',
})
const library =
  process.platform === 'win32'
    ? 'logveil_node.dll'
    : process.platform === 'darwin'
      ? 'liblogveil_node.dylib'
      : 'liblogveil_node.so'
const out = 'packages/typescript/dist'
mkdirSync(out, { recursive: true })
copyFileSync(
  join(process.env.CARGO_TARGET_DIR ?? 'target', 'release', library),
  join(out, 'logveil.node'),
)
