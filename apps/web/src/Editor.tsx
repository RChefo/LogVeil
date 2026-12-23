import { useLayoutEffect, useRef } from 'react'
import { Decoration, EditorView, keymap, lineNumbers, placeholder } from '@codemirror/view'
import { EditorState } from '@codemirror/state'
import { json } from '@codemirror/lang-json'
import { HighlightStyle, syntaxHighlighting } from '@codemirror/language'
import { defaultKeymap, history, historyKeymap } from '@codemirror/commands'
import { tags } from '@lezer/highlight'

const syntax = HighlightStyle.define([
  { tag: tags.propertyName, class: 'key' },
  { tag: tags.string, class: 'string' },
  { tag: [tags.number, tags.bool, tags.null], class: 'literal' },
])

interface Props {
  value: string
  onInput?: (value: string) => void
  marks?: [number, number][]
}
export function Editor({ value, onInput, marks }: Props) {
  const mount = useRef<HTMLDivElement>(null)
  const view = useRef<EditorView | null>(null)
  useLayoutEffect(() => {
    const editor = new EditorView({
      parent: mount.current!,
      extensions: [
        json(),
        lineNumbers(),
        syntaxHighlighting(syntax),
        EditorView.lineWrapping,
        EditorState.readOnly.of(!onInput),
        EditorView.editable.of(!!onInput),
        EditorView.contentAttributes.of({
          'aria-label': onInput ? 'JSON input' : 'Redacted JSON',
          'aria-readonly': String(!onInput),
          role: 'textbox',
          tabindex: '0',
          spellcheck: 'false',
          autocorrect: 'off',
          autocomplete: 'off',
          autocapitalize: 'off',
        }),
        ...(onInput ? [history(), keymap.of([...defaultKeymap, ...historyKeymap])] : []),
        placeholder(
          onInput ? 'Paste a JSON object or array…' : 'Redacted output will appear here.',
        ),
        EditorView.updateListener.of((update) => {
          if (update.docChanged && onInput) onInput(update.state.doc.toString())
        }),
        EditorView.decorations.of(
          Decoration.set(
            (marks ?? []).map(([from, to]) =>
              Decoration.mark({ class: 'changed' }).range(from, to),
            ),
          ),
        ),
      ],
      doc: onInput ? '' : value,
    })
    view.current = editor
    return () => {
      editor.destroy()
      view.current = null
    }
  }, [onInput, marks])
  useLayoutEffect(() => {
    const editor = view.current
    if (editor && onInput && editor.state.doc.toString() !== value)
      editor.dispatch({ changes: { from: 0, to: editor.state.doc.length, insert: value } })
  }, [value, onInput])
  return <div ref={mount} className="editor" />
}
