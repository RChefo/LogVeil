import { createRoot } from 'react-dom/client'
import { lazy, Suspense, useEffect, useState } from 'react'
import '@fontsource-variable/geist/index.css'
import '@fontsource-variable/jetbrains-mono/index.css'
import './style.css'
import '@fontsource/instrument-serif/latin-400-italic.css'
import './site.css'
import './reader.css'
import { Home } from './Home'
import { Benchmarks, Docs } from './Docs'
const Playground = lazy(() => import('./Playground').then((m) => ({ default: m.Playground })))
import { loadEngine } from './redact'
import { Moon, Sun, List, X } from '@phosphor-icons/react'

const pages = { home: 'Overview', playground: 'Playground', docs: 'Docs', benchmarks: 'Benchmarks' }
function App() {
  const [route, setRoute] = useState(location.hash)
  const [show, setShow] = useState(false)
  const [, page = 'home', sub = 'start'] = route.split('/')
  useEffect(() => {
    const change = () => {
      setRoute(location.hash)
      setShow(false)
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  useEffect(() => {
    document.title = (pages[page as keyof typeof pages] ?? 'Overview') + ' · LogVeil'
  }, [page])
  const [dark, setDark] = useState(() => matchMedia('(prefers-color-scheme: dark)').matches)
  const [ready, setReady] = useState(false)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    loadEngine()
      .then(() => setReady(true))
      .catch(() => setFailed(true))
  }, [])
  return (
    <div className={dark ? 'app dark' : 'app'}>
      <header className="wrap nav">
        <button
          type="button"
          className="skip"
          onClick={(e) => {
            e.preventDefault()
            document.querySelector('main')?.focus()
          }}
        >
          Skip to content
        </button>

        <a className="wordmark" href="#/home">
          <svg width="39" height="34" viewBox="0 0 40 34" fill="currentColor" aria-hidden="true">
            <path d="M0 1h9l13 32h-9zM12 1h7l3.2 8-3.5 8.6zM30 1h9L26 33h-9z" />
          </svg>
          LogVeil
        </a>
        <nav aria-label="Main" className={show ? 'show' : ''}>
          {Object.entries(pages).map(([key, title]) => (
            <a
              key={key}
              aria-current={page === key ? 'page' : undefined}
              onClick={() => setShow(false)}
              href={'#/' + key}
            >
              {title}
            </a>
          ))}
        </nav>
        <div className="right">
          <a
            className="version"
            href="https://github.com/RChefo/LogVeil/releases/tag/v0.1.0-rc.4"
            rel="noreferrer"
          >
            v0.1.0-rc.4
          </a>
          <button className="icon" aria-label="Switch theme" onClick={() => setDark(!dark)}>
            {dark ? <Sun /> : <Moon />}
          </button>
          <button
            className="icon menu"
            aria-expanded={show}
            aria-label="Toggle navigation"
            onClick={() => setShow(!show)}
          >
            {show ? <X /> : <List />}
          </button>
        </div>
      </header>
      {failed && (
        <p className="wrap error" role="alert">
          Local engine unavailable. Reload to retry.
        </p>
      )}
      <Suspense
        fallback={
          <p className="wrap" role="status">
            Loading editor…
          </p>
        }
      >
        {page === 'playground' ? (
          <Playground
            key={route}
            ready={ready}
            example={sub}
            strict={route.split('/')[3] === 'strict'}
          />
        ) : page === 'docs' ? (
          <Docs page={sub} />
        ) : page === 'benchmarks' ? (
          <Benchmarks />
        ) : (
          <Home ready={ready} />
        )}
      </Suspense>
      <footer className="wrap foot">
        <span>LogVeil · MIT OR Apache-2.0</span>
        <a href="#/docs/privacy">Privacy limits</a>
        <a href="#/docs/errors">Error handling</a>
      </footer>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
