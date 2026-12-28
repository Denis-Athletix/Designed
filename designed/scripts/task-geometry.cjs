const taskRoles = new Set(['container', 'decision', 'action', 'feedback', 'recovery'])

function validTaskGeometry(value) {
  return value && typeof value === 'object' && !Array.isArray(value) &&
    Object.hasOwn(value, 'container') && Object.keys(value).length >= 2 &&
    Object.entries(value).every(([role, selector]) =>
      taskRoles.has(role) && typeof selector === 'string' && selector.trim().length > 0)
}

function measureTaskGeometry(selectors) {
  const samples = {}
  const elements = {}
  const viewport = { width: document.documentElement.clientWidth, height: document.documentElement.clientHeight }
  const round = number => Math.round(number * 100) / 100
  const intersection = (first, second) => ({
    width: Math.max(0, Math.min(first.right, second.right) - Math.max(first.left, second.left)),
    height: Math.max(0, Math.min(first.bottom, second.bottom) - Math.max(first.top, second.top)),
  })

  for (const [role, selector] of Object.entries(selectors)) {
    let matches
    try {
      matches = document.querySelectorAll(selector)
    } catch {
      samples[role] = { status: 'unverified', reason: 'invalid-selector' }
      continue
    }
    if (matches.length !== 1) {
      samples[role] = { status: 'unverified', reason: matches.length ? 'ambiguous-selector' : 'missing-selector' }
      continue
    }
    const element = matches[0]
    if (!element.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) {
      samples[role] = { status: 'unverified', reason: 'no-visible-box' }
      continue
    }
    const bounds = element.getBoundingClientRect()
    if (bounds.width <= 0 || bounds.height <= 0) {
      samples[role] = { status: 'unverified', reason: 'no-visible-box' }
      continue
    }
    const visible = intersection(bounds, { top: 0, left: 0, right: viewport.width, bottom: viewport.height })
    samples[role] = {
      status: 'measured',
      bounds: {
        x: round(bounds.x), y: round(bounds.y),
        width: round(bounds.width), height: round(bounds.height),
      },
      viewportIntersection: round(visible.width * visible.height / (bounds.width * bounds.height)),
    }
    if (role === 'container') {
      const style = getComputedStyle(element)
      samples[role].contentWidth = round(element.clientWidth -
        parseFloat(style.paddingLeft) - parseFloat(style.paddingRight))
    }
    elements[role] = { element, bounds }
  }

  const textBounds = target => {
    const range = document.createRange()
    const walker = document.createTreeWalker(target, NodeFilter.SHOW_TEXT)
    const bounds = []
    while (walker.nextNode()) {
      const node = walker.currentNode
      const parent = node.parentElement
      const style = getComputedStyle(parent)
      if (!node.textContent.trim() || style.visibility !== 'visible' ||
          (style.display !== 'contents' && !parent.checkVisibility({ checkOpacity: true }))) continue
      range.selectNodeContents(node)
      bounds.push(...range.getClientRects())
    }
    return bounds
  }

  const roles = Object.keys(elements).filter(role => role !== 'container')
  const intersections = []
  for (const [index, first] of roles.entries()) {
    for (const second of roles.slice(index + 1)) {
      const a = elements[first]
      const b = elements[second]
      if (a.element.contains(b.element) || b.element.contains(a.element)) continue
      const { width, height } = intersection(a.bounds, b.bounds)
      if (width > 0 && height > 0) {
        intersections.push({ roles: [first, second], width: round(width), height: round(height) })
      }
    }
  }
  const textIntersections = []
  for (const role of ['decision', 'feedback'].filter(role => elements[role])) {
    const source = elements[role].element
    const fragments = textBounds(source)
    for (const other of ['action', 'recovery'].filter(other => elements[other])) {
      const target = elements[other]
      if (source.contains(target.element) || target.element.contains(source)) continue
      const overlappingFragments = fragments.filter(fragment => {
        const { width, height } = intersection(fragment, target.bounds)
        return width > 0 && height > 0
      }).length
      if (overlappingFragments) textIntersections.push({ text: role, target: other, overlappingFragments })
    }
  }
  return { unit: 'css-px', viewport, scroll: { x: scrollX, y: scrollY }, samples, intersections, textIntersections }
}

module.exports = { validTaskGeometry, measureTaskGeometry }
