// Serialized into Chromium. Structural selectors keep fixture content out of the report.
function collectGridSamples({ selector, limit = 500 }) {
  const root = document.documentElement
  const scopes = selector === undefined ? [document.body || root] : document.querySelectorAll(selector)
  const round = value => Math.round(value * 100) / 100
  const tolerance = 4
  const inspected = new Set()
  const pathCache = new WeakMap([[root, ':root']])
  const path = element => {
    if (pathCache.has(element)) return pathCache.get(element)
    const index = Array.prototype.indexOf.call(element.parentElement.children, element) + 1
    const result = path(element.parentElement) + ' > :nth-child(' + index + ')'
    pathCache.set(element, result)
    return result
  }
  const visible = element => element.checkVisibility({
    checkOpacity: true, checkVisibilityCSS: true, contentVisibilityAuto: true,
  })
  const transformed = css => [css.transform, css.translate, css.rotate, css.scale].some(value => value !== 'none')
  const isAutoPlaced = css => [css.gridColumnStart, css.gridColumnEnd, css.gridRowStart, css.gridRowEnd]
    .every(value => value === 'auto')
  const inspect = element => {
    const css = getComputedStyle(element)
    if (!/^(inline-)?grid$/.test(css.display) || css.writingMode !== 'horizontal-tb' ||
        !visible(element) || element.childElementCount > 60) return null

    for (let ancestor = element; ancestor; ancestor = ancestor.parentElement) {
      const style = getComputedStyle(ancestor)
      if (transformed(style) || /^(auto|scroll)$/.test(style.overflowX)) return null
    }

    const items = []
    for (const child of element.children) {
      if (!inspected.has(child)) return null
      const style = getComputedStyle(child)
      if (style.display === 'contents') return null
      if (['absolute', 'fixed', 'sticky'].includes(style.position) || transformed(style) || !visible(child)) continue
      const rect = child.getBoundingClientRect()
      if (rect.width > 0 && rect.height > 0) items.push({ child, rect, auto: isAutoPlaced(style) })
    }
    if (items.length < 2) return null

    const grid = element.getBoundingClientRect()
    const left = Math.max(0, grid.left + element.clientLeft)
    const right = Math.min(innerWidth, grid.left + element.clientLeft + element.clientWidth)
    if (right - left < 1 || grid.width < 1) return null
    const children = items.map(({ child }) => path(child))
    const issues = []
    for (let index = 0; index < items.length; index += 1) {
      const { rect, auto } = items[index]
      const overflow = { left: round(Math.max(0, left - rect.left)), right: round(Math.max(0, rect.right - right)) }
      if (Math.max(overflow.left, overflow.right) > tolerance) {
        issues.push({ kind: 'horizontal-overflow', itemSelectors: [children[index]], overflow })
      }
      if (!auto) continue
      for (let next = index + 1; next < items.length; next += 1) {
        if (!items[next].auto) continue
        const peer = items[next].rect
        const width = Math.min(rect.right, peer.right) - Math.max(rect.left, peer.left)
        const height = Math.min(rect.bottom, peer.bottom) - Math.max(rect.top, peer.top)
        if (Math.min(width, height) > tolerance) {
          issues.push({
            kind: 'item-overlap', itemSelectors: [children[index], children[next]],
            overlap: { width: round(width), height: round(height) },
          })
        }
      }
    }
    return {
      selector: path(element),
      identity: items.map(({ child }, index) => [children[index], child.localName]),
      gridWidth: round(grid.width),
      issues,
    }
  }

  const elementLimit = Math.min(500, limit)
  scan: for (const scope of scopes) {
    if (inspected.has(scope)) continue
    const walker = document.createTreeWalker(scope, NodeFilter.SHOW_ELEMENT)
    for (let element = scope; element; element = walker.nextNode()) {
      if (inspected.size === elementLimit) break scan
      inspected.add(element)
    }
  }

  const grids = []
  for (const element of inspected) {
    const sample = inspect(element)
    if (sample) grids.push(sample)
    if (grids.length === 25) break
  }
  return grids
}

function compareGridSamples(runs) {
  const maxFindings = 25
  for (const run of runs) {
    const findings = []
    run.reviewSignals.responsiveGridBreaks = findings
    if (run.responsiveGridSamples === null) {
      findings.push({ status: 'unverified', reason: 'grid-measurement-unavailable' })
      continue
    }
    const comparableRuns = runs.filter(candidate => candidate.scheme === run.scheme && candidate.viewport.width !== run.viewport.width)
      .sort((first, second) =>
        Math.abs(first.viewport.width - run.viewport.width) - Math.abs(second.viewport.width - run.viewport.width))
    for (const grid of run.responsiveGridSamples || []) {
      if (!grid.issues.length) continue
      const identity = JSON.stringify(grid.identity)
      const baseline = comparableRuns.find(candidate => candidate.responsiveGridSamples?.some(sample =>
        sample.selector === grid.selector && JSON.stringify(sample.identity) === identity && sample.issues.length === 0))
      if (!baseline) continue
      const before = baseline.responsiveGridSamples.find(sample => sample.selector === grid.selector)
      for (const issue of grid.issues) {
        findings.push({
          gridSelector: grid.selector, ...issue,
          baseline: { width: baseline.viewport.width, height: baseline.viewport.height, gridWidth: before.gridWidth },
          observed: { width: run.viewport.width, height: run.viewport.height, gridWidth: grid.gridWidth },
        })
        if (findings.length === maxFindings) break
      }
      if (findings.length === maxFindings) break
    }
  }
  for (const run of runs) delete run.responsiveGridSamples
}

// Called by the native fixture explorer while the disclosure is collapsed.
// The returned function compares the same siblings after the explorer opens it.
function captureDisclosureSiblings(disclosure, { visibleRect, structuralSelector, seen }) {
  const parent = disclosure.parentElement
  const blockDisplays = ['block', 'flow-root', 'list-item']
  const blockItem = css => {
    const displayed = blockDisplays.includes(css.display) || /^(grid|flex|table)$/.test(css.display)
    return displayed && !['absolute', 'fixed', 'sticky'].includes(css.position) && css.cssFloat === 'none'
  }
  if (parent.childElementCount > 60) return null

  const snapshot = () => {
    const parentStyle = getComputedStyle(parent)
    if (!blockDisplays.includes(parentStyle.display) || parentStyle.writingMode !== 'horizontal-tb') return null
    const parentRect = parent.getBoundingClientRect()
    const position = element => {
      const rect = visibleRect(element)
      return rect && {
        x: rect.x - parentRect.x + parent.scrollLeft,
        y: rect.y - parentRect.y + parent.scrollTop,
      }
    }
    const css = getComputedStyle(disclosure)
    const rect = visibleRect(disclosure)
    if (!rect || !blockItem(css) || css.position !== 'static' ||
        [css.transform, css.translate, css.rotate, css.scale].some(value => value !== 'none')) return null

    const peers = new Map()
    let follows = false
    for (const element of parent.children) {
      if (element === disclosure) {
        follows = true
        continue
      }
      if (!seen.has(element) || !blockItem(getComputedStyle(element))) continue
      const point = position(element)
      if (point) peers.set(element, { ...point, follows })
    }
    return {
      peers, height: rect.height, width: parentRect.width, y: position(disclosure).y,
      margins: [css.marginTop, css.marginBottom],
    }
  }
  const before = snapshot()
  if (!before?.peers.size) return null

  return () => {
    const after = snapshot()
    const tolerance = 2
    const round = value => Math.round(value * 100) / 100
    if (!after || Math.abs(after.width - before.width) > tolerance ||
        Math.abs(after.y - before.y) > tolerance || before.margins.some((value, index) => value !== after.margins[index])) {
      return []
    }

    const findings = []
    const growth = round(after.height - before.height)
    if (growth < -tolerance) return findings
    for (const [element, previous] of before.peers) {
      const current = after.peers.get(element)
      if (!current) continue
      const expectedY = previous.follows ? growth : 0
      const delta = { x: round(current.x - previous.x), y: round(current.y - previous.y) }
      const excess = { x: delta.x, y: round(delta.y - expectedY) }
      if (Math.max(Math.abs(excess.x), Math.abs(excess.y)) <= tolerance) continue
      findings.push({
        disclosureSelector: structuralSelector(disclosure), selector: structuralSelector(element),
        position: previous.follows ? 'after' : 'before', disclosureGrowth: growth,
        delta, expected: { x: 0, y: expectedY }, excess,
      })
    }
    return findings
  }
}

module.exports = { captureDisclosureSiblings, collectGridSamples, compareGridSamples }
