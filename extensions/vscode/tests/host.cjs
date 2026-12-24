const vscode = require('vscode')
const assert = require('node:assert/strict')
const fs = require('node:fs')

exports.run = async function () {
  const extension = vscode.extensions.getExtension('rchefo.logveil')
  assert.ok(extension)
  await extension.activate()
  const source = 'unselected\n{"password":"DEMO","id":1}\nend'
  const doc = await vscode.workspace.openTextDocument({ content: source, language: 'json' })
  const editor = await vscode.window.showTextDocument(doc)
  editor.selection = new vscode.Selection(doc.lineAt(1).range.start, doc.lineAt(1).range.end)
  // Only a disposable display may opt in. Never read the interactive user's clipboard.
  const clipboard = process.env.LOGVEIL_PRIVATE_DESKTOP === '1'
  if (clipboard) {
    await vscode.env.clipboard.writeText('synthetic marker')
    await vscode.commands.executeCommand('logveil.copy')
    assert.equal(await vscode.env.clipboard.readText(), '{"password":"[REDACTED]","id":1}')
    assert.equal(doc.getText(), source)
  }
  const stats = await vscode.commands.executeCommand('logveil.preview')
  assert.equal(stats.changed, 1)
  const documents = () => vscode.workspace.textDocuments.filter((d) => d.uri.scheme === 'logveil')
  assert.equal(
    documents()
      .find((d) => d.uri.path.includes('redacted'))
      .getText(),
    '{"password":"[REDACTED]","id":1}',
  )
  assert.equal(doc.getText(), source)
  await vscode.window.showTextDocument(doc, editor.viewColumn)
  editor.selection = new vscode.Selection(doc.lineAt(1).range.start, doc.lineAt(1).range.end)
  const compare = await vscode.commands.executeCommand('logveil.compare')
  assert.equal(compare.records, 1)
  assert.ok(
    documents().some((d) => d.uri.path.includes('source') && d.getText() === doc.lineAt(1).text),
  )
  assert.equal(doc.getText(), source)
  await vscode.commands.executeCommand('logveil.clear')
  await vscode.workspace
    .getConfiguration('logveil')
    .update('format', 'ndjson', vscode.ConfigurationTarget.Global)
  await vscode.workspace
    .getConfiguration('logveil')
    .update('fields', ['badge'], vscode.ConfigurationTarget.Global)
  const logs = await vscode.workspace.openTextDocument({ content: '{"badge":"DEMO"}\n{"token":2}' })
  await vscode.window.showTextDocument(logs)
  const nd = await vscode.commands.executeCommand('logveil.preview')
  assert.equal(nd.records, 2)
  assert.equal(nd.changed, 2)
  assert.ok(
    documents().some((d) => d.getText() === '{"badge":"[REDACTED]"}\n{"token":"[REDACTED]"}'),
  )
  await vscode.commands.executeCommand('logveil.clear')
  for (let n = 0; n < 30 && documents().some((d) => d.getText().trim()); n++) {
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  assert.ok(documents().every((d) => d.getText().trim() === ''))
  assert.equal(doc.getText(), source)
  fs.writeFileSync(
    process.env.LOGVEIL_EDITOR_RESULT,
    JSON.stringify({
      version: vscode.version,
      extension: extension.packageJSON.version,
      selection: true,
      clipboard,
      diff: true,
      customFields: true,
      ndjson: true,
      cleared: true,
    }),
  )
}
