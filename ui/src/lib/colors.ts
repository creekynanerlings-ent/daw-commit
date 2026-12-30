// Colours for stages and milestones: any colour code ("#ff8a3d"), shown so
// its text stays readable (4.5:1) in the dark and the light window. The
// colour kept is the one picked; what's drawn is that colour made lighter
// or darker just enough for the window it's in.

export interface Hsl {
  h: number // 0..360
  s: number // 0..100
  l: number // 0..100
}

// The panels chips sit on (tokens.css): the worse of the panel and the page.
const PANELS = { dark: ['#161021', '#0e0a15'], light: ['#ffffff', '#f6f3fb'] } as const
const TINT = 0.14 // how much of the colour is in a chip's background

export function parseHex(hex: string): [number, number, number] | null {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex.trim())
  if (!m) return null
  const n = parseInt(m[1], 16)
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}

export function toHex([r, g, b]: [number, number, number]): string {
  return '#' + [r, g, b].map(x => Math.round(Math.max(0, Math.min(255, x))).toString(16).padStart(2, '0')).join('')
}

export function hexToHsl(hex: string): Hsl {
  const rgb = parseHex(hex) ?? [166, 120, 255]
  const [r, g, b] = rgb.map(x => x / 255)
  const max = Math.max(r, g, b)
  const min = Math.min(r, g, b)
  const l = (max + min) / 2
  let h = 0
  let s = 0
  if (max !== min) {
    const d = max - min
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min)
    h = max === r ? (g - b) / d + (g < b ? 6 : 0) : max === g ? (b - r) / d + 2 : (r - g) / d + 4
    h *= 60
  }
  return { h, s: s * 100, l: l * 100 }
}

export function hslToHex({ h, s, l }: Hsl): string {
  const S = s / 100
  const L = l / 100
  const k = (n: number) => (n + h / 30) % 12
  const a = S * Math.min(L, 1 - L)
  const f = (n: number) => L - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)))
  return toHex([f(0) * 255, f(8) * 255, f(4) * 255])
}

function luminance(rgb: [number, number, number]): number {
  const [r, g, b] = rgb.map(v => {
    const c = v / 255
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

export function contrast(a: string, b: string): number {
  const la = luminance(parseHex(a) ?? [0, 0, 0])
  const lb = luminance(parseHex(b) ?? [0, 0, 0])
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)
}

function mix(a: string, b: string, t: number): string {
  const x = parseHex(a) ?? [0, 0, 0]
  const y = parseHex(b) ?? [0, 0, 0]
  return toHex([0, 1, 2].map(i => x[i] * t + y[i] * (1 - t)) as [number, number, number])
}

/** The colour as drawn in a window: the picked one, made lighter (dark
 * window) or darker (light window) just enough for its text to be readable
 * on a chip there. */
export function ink(hex: string, dark: boolean): string {
  const base = parseHex(hex) ? hex.toLowerCase() : '#a678ff'
  const panels = dark ? PANELS.dark : PANELS.light
  const ok = (c: string) => panels.every(p => contrast(c, mix(c, p, TINT)) >= 4.5)
  if (ok(base)) return base
  const hsl = hexToHsl(base)
  for (let step = 1; step <= 100; step++) {
    const l = dark ? hsl.l + step : hsl.l - step
    if (l < 0 || l > 100) break
    const c = hslToHex({ ...hsl, l })
    if (ok(c)) return c
  }
  return dark ? '#ffffff' : '#000000'
}

/** Names for a colour, for people who can't see it ("orange", "light blue"). */
export function colorName(hex: string): string {
  const { h, s, l } = hexToHsl(hex)
  if (s < 12) return l > 85 ? 'white' : l < 15 ? 'black' : 'grey'
  const names: [number, string][] = [[15, 'red'], [40, 'orange'], [65, 'yellow'], [90, 'lime'], [160, 'green'],
    [195, 'teal'], [250, 'blue'], [290, 'purple'], [335, 'pink'], [360, 'red']]
  const name = names.find(([end]) => h < end)?.[1] ?? 'red'
  return (l > 72 ? 'light ' : l < 32 ? 'dark ' : '') + name
}

/** Quick picks in the colour picker. */
export const SWATCHES = ['#ff9a76', '#f2c46d', '#c8e66b', '#5fd08a', '#4fd1c5', '#93b2ff', '#a678ff', '#ff7ad9',
  '#e5484d', '#b7adc9']
