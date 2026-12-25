// Each topic is drawn with a solid shape and a lighter one.
const DRAWINGS = {
  economy: [
    'M12 120V70l26 16V70l26 16V70l26 16v34Z',
    'M94 120V30h15v90Z',
  ],
  finance: [
    'M14 120v-9h92v9ZM20 64h80v8H20ZM26 72h10v39H26ZM45 72h10v39H45ZM65 72h10v39H65ZM84 72h10v39H84Z',
    'M12 61 60 32l48 29Z',
  ],
  health: [
    'M16 120V58h88v62H72V92H48v28Z',
    'M53 8h14v13h13v14H67v13H53V35H40V21h13Z',
  ],
  education: [
    'M58 112C44 100 26 98 8 102V52c18-4 36-2 50 10ZM62 112c14-12 32-14 50-10V52c-18-4-36-2-50 10Z',
    'M8 114h104v6H8Z',
  ],
  work: [
    'M34.6 37.4a13.4 13.4 0 1 0 26.9 0a13.4 13.4 0 1 0 -26.9 0ZM29.8 120V73.9a18.2 20.2 0 0 1 36.5 0V120Z',
    'M84 120V54h7v66ZM70 38h35v16H70Z',
  ],
  living: [
    'M24 68h72v52H70V90H50v30H24Z',
    'M10 70 60 28l50 42Z',
  ],
  society: [
    'M46.6 37.4a13.4 13.4 0 1 0 26.9 0a13.4 13.4 0 1 0 -26.9 0ZM41.8 120V73.9a18.2 20.2 0 0 1 36.5 0V120Z',
    'M14.2 59.8a9.8 9.8 0 1 0 19.6 0a9.8 9.8 0 1 0 -19.6 0ZM10.7 120V86.4a13.3 14.7 0 0 1 26.6 0V120ZM86.2 59.8a9.8 9.8 0 1 0 19.6 0a9.8 9.8 0 1 0 -19.6 0ZM82.7 120V86.4a13.3 14.7 0 0 1 26.6 0V120Z',
  ],
  environment: [
    'M12 58a28 28 0 1 0 56 0a28 28 0 1 0-56 0ZM36 80h8v40h-8Z',
    'M89 60h6v60h-6ZM92 62 88 24h8ZM90 56l28 18-4 6ZM94 56 66 74l4 6Z',
  ],
}

export function TopicPicture({ id }) {
  const [solid, light] = DRAWINGS[id]
  return (
    <svg viewBox="0 0 120 124" aria-hidden="true">
      <path d={solid} fillRule="evenodd" />
      <path d={light} fillRule="evenodd" opacity="0.6" />
    </svg>
  )
}
