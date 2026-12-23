import { useState } from 'react'
import { Check, CopySimple, DownloadSimple } from '@phosphor-icons/react'

export function Copy({
  value,
  label = 'Copy output',
  text = false,
}: {
  value: string
  label?: string
  text?: boolean
}) {
  const [state, setState] = useState('')
  async function copy() {
    try {
      await navigator.clipboard.writeText(value)
      setState('Copied')
    } catch {
      setState('Copy failed')
    }
    setTimeout(() => setState(''), 2000)
  }
  return (
    <button className="icon copy" aria-label={label} title={label} disabled={!value} onClick={copy}>
      {state === 'Copied' ? <Check /> : <CopySimple />}
      {text ? 'Copy' : ''}
      <span role="status" className={state ? 'notice' : 'sr'}>
        {state}
      </span>
    </button>
  )
}

export function Download({ value }: { value: string }) {
  function save() {
    const url = URL.createObjectURL(new Blob([value + '\n'], { type: 'application/json' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'logveil-clean.json'
    anchor.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return (
    <button
      className="icon"
      disabled={!value}
      onClick={save}
      title="Download output"
      aria-label="Download output"
    >
      <DownloadSimple />
    </button>
  )
}
