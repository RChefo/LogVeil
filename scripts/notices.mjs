import { execFileSync } from 'node:child_process'
import { dirname, join } from 'node:path'
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'

// Gather installed dependency notices for local candidate review. Avoid absolute
// machine paths in the distributed notice. License selection still needs review.
export function notices(
  web,
  linuxCli = false,
  python = false,
  linuxTarget = 'x86_64-unknown-linux-musl',
  nativeTarget = undefined,
  only = undefined,
) {
  const entries = []
  const add = (name, license, directory) => {
    const files = readdirSync(directory, { withFileTypes: true })
      .filter((f) => f.isFile() && /^(license|licence|copying|notice)([.\-_].*)?$/i.test(f.name))
      .map((f) => f.name)
      .sort()
    let body = files.map((f) => readFileSync(join(directory, f), 'utf8').trim()).join('\n\n')
    // These four crates share the upstream license at their pinned revisions.
    if (
      !body &&
      [
        'napi v3.18.0',
        'napi-derive v3.9.0',
        'napi-derive-backend v9.0.0',
        'napi-sys v3.4.1',
      ].includes(name)
    ) {
      body = readFileSync('docs/licenses/napi-rs.txt', 'utf8')
    }
    if (!body) console.warn('Check upstream license text for ' + name)
    entries.push([name, license, body])
  }
  if (web === true) {
    const lock = JSON.parse(readFileSync('package-lock.json', 'utf8'))
    for (const [path, entry] of Object.entries(lock.packages)) {
      if (!path.includes('node_modules/') || entry.dev || entry.link) continue
      const pkg = JSON.parse(readFileSync(join(path, 'package.json'), 'utf8'))
      add(pkg.name + ' ' + pkg.version, pkg.license, path)
    }
  }
  const run = (file, args) =>
    execFileSync(file, args, { encoding: 'utf8', maxBuffer: 16 * 1024 * 1024 })
  const target = linuxCli
    ? linuxTarget
    : web
      ? 'wasm32-unknown-unknown'
      : (nativeTarget ?? run('rustc', ['-vV']).match(/host: (\S+)/)[1])
  const packages = only
    ? ['-p', only]
    : python
      ? ['-p', 'logveil-python']
      : linuxCli
        ? ['-p', 'logveil-cli']
        : web
          ? ['-p', 'logveil-wasm']
          : ['-p', 'logveil-cli', '-p', 'logveil-node']
  const lines = run('cargo', [
    'tree',
    '--locked',
    ...packages,
    '--target',
    target,
    '--edges',
    'normal',
    '--prefix',
    'none',
  ]).split(/\r?\n/)
  const wanted = new Set(lines.map((line) => line.split(' ').slice(0, 2).join(' ')))
  const metadata = JSON.parse(
    run('cargo', ['metadata', '--locked', '--format-version', '1', '--filter-platform', target]),
  )
  for (const pkg of metadata.packages) {
    const name = pkg.name + ' v' + pkg.version
    if (pkg.source && wanted.has(name)) add(name, pkg.license, dirname(pkg.manifest_path))
  }
  if (!entries.length) throw Error('Dependency notices unavailable')
  return entries
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([name, license, body]) => [name, license, body].join('\n'))
    .join('\n\n----\n\n')
}

if (process.argv.includes('--python'))
  writeFileSync('packages/python/src/logveil_sdk/THIRD-PARTY.txt', notices(false, false, true))
if (process.argv.includes('--linux-cli'))
  writeFileSync('target/x86_64-unknown-linux-musl/release/THIRD-PARTY.txt', notices(false, true))
if (process.argv.includes('--web')) writeFileSync('apps/web/dist/THIRD-PARTY.txt', notices(true))
