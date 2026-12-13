import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { LogoIcon } from './Icons'

// PR #310 replaced the derived black-tile logo with the owner's original
// logo everywhere, but shipped no test. These pin that: the original
// /logo.png asset, no black tile background, no small derived variant.
describe('LogoIcon', () => {
  it('renders the original logo asset, not the small derived variant', () => {
    const { container } = render(<LogoIcon />)
    const img = container.querySelector('img')
    expect(img).not.toBeNull()
    expect(img?.getAttribute('src')).toBe('/logo.png')
  })

  it('has no black tile background', () => {
    const { container } = render(<LogoIcon />)
    const img = container.querySelector('img') as HTMLImageElement
    expect(img.style.background).toBe('')
    expect(img.style.backgroundColor).toBe('')
    expect(container.querySelector('div')).toBeNull()
  })

  it('honours size and keeps the whole logo visible', () => {
    const { container } = render(<LogoIcon size={42} />)
    const img = container.querySelector('img') as HTMLImageElement
    expect(img.getAttribute('width')).toBe('42')
    expect(img.getAttribute('height')).toBe('42')
    expect(img.style.objectFit).toBe('contain')
    expect(img.getAttribute('draggable')).toBe('false')
  })
})
