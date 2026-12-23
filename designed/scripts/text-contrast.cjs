// Inspect solid foregrounds and backdrops through the same ancestor paint groups.
function collectTextContrast({ selector, limit = 500, hoverTarget, baseline = false }) {
  if (!document.body || matchMedia('(forced-colors: active)').matches) return []
  const roots = selector === undefined ? [document.body] : [...document.querySelectorAll(selector)]
  const hover = hoverTarget && document.querySelector(hoverTarget)
  const hoverSiblings = new Set()
  if (hover) {
    let branch = hover
    for (let depth = 0; branch?.parentElement && depth < 8; depth++, branch = branch.parentElement) {
      if (branch.parentElement === document.documentElement || (depth > 0 && branch.parentElement === document.body)) break
      for (const sibling of [...branch.parentElement.children].slice(0, 60)) {
        if (sibling !== branch) hoverSiblings.add(sibling)
      }
    }
  }

  const styles = new WeakMap()
  const style = node => {
    if (!styles.has(node)) styles.set(node, getComputedStyle(node))
    return styles.get(node)
  }
  const parseColor = value => {
    const match = /^rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)$/.exec(value)
    return match ? [Number(match[1]), Number(match[2]), Number(match[3]), Number(match[4] ?? 1)] : null
  }
  const mix = (top, bottom) => {
    const alpha = top[3] + bottom[3] * (1 - top[3])
    if (!alpha) return [0, 0, 0, 0]
    return [
      ...top.slice(0, 3).map((value, index) =>
        (value * top[3] + bottom[index] * bottom[3] * (1 - top[3])) / alpha),
      alpha,
    ]
  }
  const blank = [0, 0, 0, 0]
  const linear = value => value <= 10.31475 ? value / (255 * 12.92) : ((value / 255 + 0.055) / 1.055) ** 2.4
  const luminance = value => 0.2126 * linear(value[0]) + 0.7152 * linear(value[1]) + 0.0722 * linear(value[2])
  const paths = new WeakMap([[document.documentElement, ':root']])
  const path = element => {
    if (!paths.has(element)) {
      const position = Array.prototype.indexOf.call(element.parentElement.children, element) + 1
      paths.set(element, path(element.parentElement) + ' > :nth-child(' + position + ')')
    }
    return paths.get(element)
  }
  const ratioFor = (element, css) => {
    let foreground = parseColor(css.webkitTextFillColor || css.color)
    let backdrop = blank
    if (!foreground || !foreground[3]) return null
    for (let node = element, depth = 0; node; node = node.parentElement, depth++) {
      if (depth > 50) return null
      const ancestor = style(node)
      if (ancestor.filter !== 'none' || ancestor.backdropFilter !== 'none' || ancestor.mixBlendMode !== 'normal' ||
          ancestor.transform !== 'none' || ancestor.scale !== 'none' || ancestor.rotate !== 'none' ||
          ancestor.translate !== 'none' || ancestor.clipPath !== 'none' || ancestor.maskImage !== 'none' ||
          ancestor.visibility !== 'visible') return null
      if (ancestor.display === 'contents') continue
      if (backdrop[3] < 1 || foreground[3] < 1) {
        const background = parseColor(ancestor.backgroundColor)
        if (!background || ancestor.backgroundImage !== 'none') return null
        if (background[3] && ['text', 'border-area'].includes(ancestor.backgroundClip)) return null
        backdrop = mix(backdrop, background)
        foreground = mix(foreground, background)
      }
      const opacity = Number(ancestor.opacity)
      backdrop[3] *= opacity
      foreground[3] *= opacity
    }
    if (backdrop[3] < 1 || foreground[3] < 1) {
      // Chromium paints the normal/light canvas white. Other canvas colors need an explicit backing surface.
      if (!['normal', 'light', 'only light'].includes(style(document.documentElement).colorScheme)) return null
      const canvas = [255, 255, 255, 1]
      backdrop = mix(backdrop, canvas)
      foreground = mix(foreground, canvas)
    }
    const a = luminance(foreground)
    const b = luminance(backdrop)
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
  }

  const samples = []
  const seen = new Set()
  for (const root of roots) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT)
    for (let element = walker.currentNode; element; element = walker.nextNode()) {
      if (seen.has(element)) continue
      if (seen.size >= Math.min(limit, 1000) || samples.length >= 100) return samples
      seen.add(element)
      let sibling = element
      if (hover) {
        for (let depth = 0; sibling && depth < 40 && !hoverSiblings.has(sibling); depth++) {
          sibling = sibling.parentElement
        }
        if (!sibling || !hoverSiblings.has(sibling) || (baseline && sibling.matches(':hover'))) continue
      }
      if (element.closest('[hidden],[inert],[aria-hidden=true],:disabled,[aria-disabled=true],svg,canvas')) continue
      const css = style(element)
      if (css.display === 'contents' || css.display === 'none' || css.textShadow !== 'none' ||
          parseFloat(css.webkitTextStrokeWidth) > 0 || css.writingMode !== 'horizontal-tb') continue
      let content = ''
      for (const child of element.childNodes) {
        if (child.nodeType !== Node.TEXT_NODE || !child.data.trim()) continue
        const range = document.createRange()
        range.selectNodeContents(child)
        if ([...range.getClientRects()].some(rect => rect.width >= 3 && rect.height >= 5 &&
          rect.left >= 0 && rect.right <= innerWidth && rect.top >= 0 && rect.bottom <= innerHeight &&
          element.contains(document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2)))) {
          content += child.data
        }
        if (content.length > 500) break
      }
      content = content.trim().replace(/\s+/g, ' ')
      if (!content || content.length > 500) continue
      const ratio = ratioFor(element, css)
      if (ratio === null) continue
      const fontSize = parseFloat(css.fontSize)
      const threshold = fontSize >= 24 || (fontSize >= 18.667 && Number(css.fontWeight) >= 700) ? 3 : 4.5
      // A local matching key guards against comparing different labels occupying the same position.
      let fingerprint = 2166136261
      for (let index = 0; index < content.length; index++) {
        fingerprint = Math.imul(fingerprint ^ content.charCodeAt(index), 16777619)
      }
      samples.push({
        selector: path(element),
        matchingKey: [element.localName, element.getAttribute('role'), content.length, fingerprint].join('|'),
        threshold, ratio,
      })
    }
  }
  return samples
}

function contrastRegressions(before, after) {
  const previous = new Map(before.map(item => [item.selector, item]))
  const regressions = []
  const round = ratio => Math.round(ratio * 100) / 100
  for (const item of after) {
    const first = previous.get(item.selector)
    if (!first || first.matchingKey !== item.matchingKey || first.threshold !== item.threshold ||
        first.ratio < first.threshold || item.ratio >= item.threshold || first.ratio - item.ratio < 0.1) continue
    regressions.push({
      selector: item.selector,
      status: 'low-contrast',
      beforeRatio: round(first.ratio),
      afterRatio: Math.floor(item.ratio * 100) / 100,
      threshold: item.threshold,
    })
    if (regressions.length === 25) break
  }
  return regressions
}

function compareThemeContrast(runs) {
  const bySize = new Map()
  for (const run of runs) {
    const { width, height, devicePixelRatio, scrollX, scrollY } = run.viewport
    const key = [width, height, devicePixelRatio, scrollX, scrollY].join('|')
    if (!bySize.has(key)) bySize.set(key, {})
    bySize.get(key)[run.scheme] = run
    run.reviewSignals.themeContrastRegression = []
  }
  for (const { light, dark } of bySize.values()) {
    if (!light?.themeContrastSamples || !dark?.themeContrastSamples) continue
    for (const [first, second] of [[light, dark], [dark, light]]) {
      second.reviewSignals.themeContrastRegression =
        contrastRegressions(first.themeContrastSamples, second.themeContrastSamples)
          .map(item => ({ ...item, fromScheme: first.scheme, toScheme: second.scheme }))
    }
  }
  for (const run of runs) delete run.themeContrastSamples
}

module.exports = { collectTextContrast, compareThemeContrast, contrastRegressions }
