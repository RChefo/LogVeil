import { notices } from './notices.mjs'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { copyFileSync, cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { createRequire } from 'node:module'
import assert from 'node:assert/strict'

const version = JSON.parse(readFileSync('package.json', 'utf8')).version
const name = ['logveil', version, process.platform, process.arch].join('-')
const parent = resolve(process.env.CARGO_TARGET_DIR ?? 'target', 'candidates')
mkdirSync(parent, { recursive: true })
const stage = mkdtempSync(join(parent, 'build-'))
const folder = join(stage, name)
mkdirSync(folder)
writeFileSync(join(folder, 'THIRD-PARTY.txt'), notices(false))
const exe = process.platform === 'win32' ? 'logveil.exe' : 'logveil'
copyFileSync(join(parent, '..', 'release', exe), join(folder, exe))
for (const file of ['LICENSE', 'SECURITY.md', 'CHANGELOG.md'])
  copyFileSync(file, join(folder, file))
for (const file of ['logveil.toml', 'events.ndjson'])
  copyFileSync('examples/' + file, join(folder, file))
mkdirSync(join(folder, 'sdk'))
copyFileSync('packages/typescript/package.json', join(folder, 'sdk/package.json'))
for (const file of ['logveil.node', 'index.js', 'index.d.ts']) {
  mkdirSync(join(folder, 'sdk/dist'), { recursive: true })
  copyFileSync('packages/typescript/dist/' + file, join(folder, 'sdk/dist', file))
}
cpSync('docs/api.md', join(folder, 'API.md'))
writeFileSync(
  join(folder, 'START.txt'),
  [
    'LogVeil ' + version + ' / local candidate / ' + process.platform + ' ' + process.arch,
    'Unsigned candidate for evaluation. MIT terms remain provisional. Do not distribute.',
    'Run ./logveil redact events.ndjson -c logveil.toml in this directory.',
    'On Windows use .\\logveil.exe instead. Use a fresh output path with -o.',
    'The sdk folder contains the matching native Node addon and typings.',
    'Install only from a trusted local folder. Review SECURITY.md and API.md.',
    'Links in API.md refer to the full source checkout. This build is unsigned.',
  ].join('\n'),
)
const archive = join(stage, name + '.tar.gz')
execFileSync('tar', ['-czf', archive, '-C', stage, name])
const digest = createHash('sha256').update(readFileSync(archive)).digest('hex')
writeFileSync(archive + '.sha256', digest + '  ' + name + '.tar.gz\n')
const testDir = join(stage, 'unpacked')
mkdirSync(testDir)
execFileSync('tar', ['-xzf', archive, '-C', testDir])
const unpacked = join(testDir, name)
const versionOutput = execFileSync(join(unpacked, exe), ['--version'], { encoding: 'utf8' })
assert.ok(versionOutput.includes(version))
const result = execFileSync(
  join(unpacked, exe),
  ['redact', 'events.ndjson', '-c', 'logveil.toml'],
  { cwd: unpacked, encoding: 'utf8' },
)
assert.ok(!result.includes('DEMO') && result.includes('[REDACTED]'))
const sdk = createRequire(import.meta.url)(join(unpacked, 'sdk'))
assert.deepEqual(sdk.createRedactor()({ token: 'DEMO' }), { token: '[REDACTED]' })
console.log(archive)
console.log(digest)
