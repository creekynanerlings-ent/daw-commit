import { describe, expect, it, vi } from 'vitest'
import { dialog } from './dialog'

function setUp(html: string) {
  document.body.innerHTML = `<button id="opener">Open</button><div id="d">${html}</div><button id="after">After</button>`
  const opener = document.getElementById('opener') as HTMLButtonElement
  opener.focus()
  return { opener, node: document.getElementById('d') as HTMLElement }
}

const tick = () => new Promise(r => setTimeout(r, 0))
const key = (node: HTMLElement, k: string, shift = false) =>
  node.dispatchEvent(new KeyboardEvent('keydown', { key: k, shiftKey: shift, bubbles: true, cancelable: true }))

describe('dialog', () => {
  it('moves focus into the dialog, to its first control', async () => {
    const { node } = setUp('<p>Text</p><button id="a">A</button><button id="b">B</button>')
    dialog(node)
    await tick()
    expect(document.activeElement?.id).toBe('a')
  })

  it('prefers the control marked data-autofocus', async () => {
    const { node } = setUp('<button id="a">A</button><button id="b" data-autofocus>B</button>')
    dialog(node)
    await tick()
    expect(document.activeElement?.id).toBe('b')
  })

  it('keeps Tab and Shift+Tab inside it', async () => {
    const { node } = setUp('<button id="a">A</button><button id="b">B</button>')
    dialog(node)
    await tick()
    ;(document.getElementById('b') as HTMLElement).focus()
    key(node, 'Tab')
    expect(document.activeElement?.id).toBe('a')
    key(node, 'Tab', true)
    expect(document.activeElement?.id).toBe('b')
  })

  it('closes on Esc, only when it may', async () => {
    const { node } = setUp('<button>A</button>')
    const onescape = vi.fn()
    const a = dialog(node, { onescape })
    key(node, 'Escape')
    expect(onescape).toHaveBeenCalledOnce()
    a.update({}) // (busy: Esc does nothing)
    key(node, 'Escape')
    expect(onescape).toHaveBeenCalledOnce()
  })

  it('gives focus back when it closes', async () => {
    const { node, opener } = setUp('<button>A</button>')
    const a = dialog(node)
    await tick()
    expect(document.activeElement).not.toBe(opener)
    a.destroy()
    expect(document.activeElement).toBe(opener)
  })

  it('focuses the dialog itself when it has no controls', async () => {
    const { node } = setUp('<p>Only text</p>')
    dialog(node)
    await tick()
    expect(document.activeElement).toBe(node)
  })
})
