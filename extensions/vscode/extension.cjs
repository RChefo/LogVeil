const vscode = require('vscode')
const scheme = 'logveil'
function activate(context) {
  const content = new Map()
  const changes = new vscode.EventEmitter()
  let generation = 0
  function reset() {
    const previous = Array.from(content.keys())
    content.clear()
    for (const uri of previous) changes.fire(vscode.Uri.parse(uri))
  }
  const bind = (name, fn) =>
    context.subscriptions.push(
      vscode.commands.registerCommand('logveil.' + name, async () => {
        try {
          return await fn()
        } catch {
          // Never include exceptions, input text, configuration or file names.
          void vscode.window.showErrorMessage(
            'LogVeil could not complete this action. Check format, policy, size and destination.',
          )
          return undefined
        }
      }),
    )
  context.subscriptions.push(
    changes,
    vscode.workspace.registerTextDocumentContentProvider(scheme, {
      onDidChange: changes.event,
      // Some compatible hosts skip empty-string change notifications.
      // A single space replaces both sides even if the tab remains open.
      provideTextDocumentContent: (uri) => content.get(uri.toString()) ?? ' ',
    }),
    vscode.workspace.onDidCloseTextDocument((doc) => {
      if (doc.uri.scheme === scheme) content.delete(doc.uri.toString())
    }),
    { dispose: () => content.clear() },
  )
  bind('clear', async () => {
    reset()
    const groups = vscode.window.tabGroups
    const ours = groups.all.flatMap((group) =>
      group.tabs.filter(
        ({ input }) =>
          input?.uri?.scheme === scheme ||
          (input?.original?.scheme === scheme && input?.modified?.scheme === scheme),
      ),
    )
    if (ours.length) await groups.close(ours, true)
  })
  bind('profile', async () => {
    const profile = await vscode.window.showQuickPick(['strict', 'standard', 'custom'], {
      title: 'LogVeil profile',
    })
    if (profile)
      await vscode.workspace
        .getConfiguration('logveil')
        .update('profile', profile, vscode.ConfigurationTarget.Global)
  })
  for (const operation of ['preview', 'compare', 'copy', 'export']) {
    bind(operation, async () => {
      const editor = vscode.window.activeTextEditor
      if (!editor || editor.selections.length !== 1) throw Error()
      const doc = editor.document
      const range = editor.selection.isEmpty ? undefined : editor.selection
      if (range && doc.offsetAt(range.end) - doc.offsetAt(range.start) > 4194304) throw Error()
      if (!range && doc.offsetAt(doc.lineAt(doc.lineCount - 1).range.end) > 4194304) throw Error()
      const raw = doc.getText(range)
      const settings = vscode.workspace.getConfiguration('logveil')
      const local = await import('./local.mjs')
      const format = local.formatFor(doc.uri.path, settings.get('format', 'auto'))
      const result = await local.redact(raw, format, {
        mode: settings.get('profile', 'strict'),
        fields: settings.get('fields', []),
        rules: settings.get('rules', []),
      })
      if (operation === 'copy') {
        await vscode.env.clipboard.writeText(result.output)
      } else if (operation === 'export') {
        const dest = await vscode.window.showSaveDialog({
          title: 'Export to a new local file',
          saveLabel: 'Create redacted copy',
          filters: { 'Structured logs': [format] },
        })
        if (!dest) return
        if (dest.scheme !== 'file') throw Error()
        await local.saveNew(dest.fsPath, result.output)
      } else {
        reset()
        generation++
        const virtual = (side, value) => {
          const uri = vscode.Uri.parse(
            scheme + ':/preview-' + generation + '/' + side + '.' + format,
          )
          content.set(uri.toString(), value)
          return uri
        }
        const safe = virtual('redacted', result.output)
        if (operation === 'compare') {
          await vscode.commands.executeCommand(
            'vscode.diff',
            virtual('source', raw),
            safe,
            'LogVeil · Original ↔ Redacted',
            { preview: true },
          )
        } else {
          const preview = await vscode.workspace.openTextDocument(safe)
          await vscode.window.showTextDocument(preview, {
            preview: true,
            viewColumn: vscode.ViewColumn.Beside,
          })
        }
      }
      const s = result.stats
      vscode.window.setStatusBarMessage(
        'LogVeil · ' +
          s.records +
          ' records · ' +
          s.matched +
          ' matched · ' +
          s.changed +
          ' changed · ' +
          s.removed +
          ' removed · ' +
          s.ms +
          ' ms',
        12000,
      )
      return s
    })
  }
}
module.exports = { activate }
