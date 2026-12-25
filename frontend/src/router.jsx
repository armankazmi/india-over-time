import { useSyncExternalStore } from 'react'

const MOVED = 'app:navigate'

function subscribe(onChange) {
  window.addEventListener('popstate', onChange)
  window.addEventListener(MOVED, onChange)
  return () => {
    window.removeEventListener('popstate', onChange)
    window.removeEventListener(MOVED, onChange)
  }
}

export function usePath() {
  return useSyncExternalStore(subscribe, () => window.location.pathname.replace(/(.)\/$/, '$1'))
}

export function useQuery(name) {
  return useSyncExternalStore(subscribe, () => new URLSearchParams(window.location.search).get(name))
}

export function navigate(to, { replace = false } = {}) {
  if (to === window.location.pathname + window.location.search) return
  window.history[replace ? 'replaceState' : 'pushState'](null, '', to)
  window.dispatchEvent(new Event(MOVED))
}

export function Link({ to, onClick, children, ...rest }) {
  function open(event) {
    onClick?.(event)
    // Leave new tabs and windows to the browser.
    if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    event.preventDefault()
    navigate(to)
  }
  return <a href={to} onClick={open} {...rest}>{children}</a>
}
