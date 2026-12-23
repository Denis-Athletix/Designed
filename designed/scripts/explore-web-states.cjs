// Serialized into Chromium. Keep observations limited to structural selectors,
// native state, geometry, and the scroll-region fields emitted by the probe.
function exploreStates(probe, { selector, limit = 500 }, captureDisclosureSiblings) {
  const elementLimit = Math.min(limit, 500)
  const traceLimit = 12
  const geometryTolerance = 0.5
  const geometryChangeLimit = 20
  const disclosureFindingLimit = 25
  const root = document.documentElement
  const scopes = selector === undefined ? [document.body || root] : document.querySelectorAll(selector)
  const traces = []
  const disclosureSiblingDisplacement = []
  const skipped = {}
  const limitations = [
    'Trusted local fixture with JavaScript disabled and subframes blocked.',
    'Rendered light DOM only. Geometry does not establish pointer reachability or keyboard operation.',
    'Native properties and programmatic focus only. Synthetic values do not exercise input events or user-edit-only constraints.',
    'No submissions, custom interaction workflows, or product outcome verification.',
    'Expanded scroll regions are sampled once within the disclosure subtree.',
    'Geometry comparisons are synchronous viewport samples. They can include expected reflow or scrolling and do not measure animation.',
  ]
  const elements = []
  const previousGeometry = new WeakMap()
  const paths = new WeakMap([[root, ':root']])
  const activeDisclosures = []
  let truncated = false

  const skip = reason => { skipped[reason] = (skipped[reason] || 0) + 1 }
  const structuralSelector = element => {
    let node = element
    const ancestors = []
    while (!paths.has(node)) {
      let index = 1
      for (let sibling = node.previousElementSibling; sibling; sibling = sibling.previousElementSibling) index++
      ancestors.push([node, index])
      node = node.parentElement
    }
    let result = paths.get(node)
    for (const [child, index] of ancestors.reverse()) {
      result += ' > :nth-child(' + index + ')'
      paths.set(child, result)
    }
    return result
  }
  const round = value => Math.round(value * 100) / 100
  const rect = element => {
    const { x, y, width, height } = element.getBoundingClientRect()
    return { x: round(x), y: round(y), width: round(width), height: round(height) }
  }
  const summary = element => element.querySelector(':scope > summary')
  const visibleRect = element => {
    if (element.checkVisibility && !element.checkVisibility({
      checkOpacity: true, checkVisibilityCSS: true, contentVisibilityAuto: true,
    })) return null
    const geometry = rect(element)
    if (!geometry.width || !geometry.height || getComputedStyle(element).visibility !== 'visible') return null
    for (let ancestor = element.parentElement; ancestor; ancestor = ancestor.parentElement) {
      const css = getComputedStyle(ancestor)
      if (css.contentVisibility === 'hidden' || Number(css.opacity) === 0) return null
      if (ancestor instanceof HTMLDetailsElement && !ancestor.open && !summary(ancestor)?.contains(element)) {
        return null
      }
    }
    return geometry
  }

  const compareGeometry = (before, after) => {
    const changes = []
    let comparedCount = 0
    let changedCount = 0
    for (const [element, currentRect] of after.rects) {
      const previousRect = before.rects.get(element)
      if (!previousRect) continue
      comparedCount++
      const delta = {
        x: round(currentRect.x - previousRect.x),
        y: round(currentRect.y - previousRect.y),
        width: round(currentRect.width - previousRect.width),
        height: round(currentRect.height - previousRect.height),
      }
      const moved = Math.hypot(delta.x, delta.y) > geometryTolerance
      const resized = Math.max(Math.abs(delta.width), Math.abs(delta.height)) > geometryTolerance
      if (!moved && !resized) continue
      changedCount++
      if (changes.length < geometryChangeLimit) {
        changes.push({
          selector: structuralSelector(element), before: previousRect, after: currentRect,
          delta, moved, resized,
        })
      }
    }
    return {
      fromState: before.state,
      comparedCount,
      newlyMeasurableCount: after.rects.size - comparedCount,
      noLongerMeasurableCount: before.rects.size - comparedCount,
      changedCount,
      scrollDelta: { x: round(after.scrollX - before.scrollX), y: round(after.scrollY - before.scrollY) },
      changes,
    }
  }

  const addStep = (element, trace, step) => {
    // Key snapshots by node identity. The trigger comes first in capped reports.
    const rects = new Map()
    for (const candidate of new Set([element, ...elements])) {
      const geometry = visibleRect(candidate)
      if (geometry) rects.set(candidate, geometry)
    }
    const snapshot = { state: step.state, rects, scrollX: window.scrollX, scrollY: window.scrollY }
    const before = previousGeometry.get(trace)
    if (before) step.geometryComparison = compareGeometry(before, snapshot)
    trace.steps.push(step)
    if (step.state === 'restored') previousGeometry.delete(trace)
    else previousGeometry.set(trace, snapshot)
  }

  const addTrace = (element, kind) => {
    const trace = {
      kind,
      selector: structuralSelector(element),
      expandedAncestorSelectors: activeDisclosures.map(({ trace }) => trace.selector),
      steps: [],
    }
    traces.push(trace)
    return trace
  }
  const disclosureStep = (element, state) => ({ state, open: element.open, rect: rect(element) })
  const expand = (element, trace) => {
    const initialOpen = element.open
    addStep(element, trace, disclosureStep(element, 'initial'))
    activeDisclosures.push({ element, trace, initialOpen })
    if (initialOpen) {
      element.open = false
      addStep(element, trace, disclosureStep(element, 'collapsed'))
    }
    const remainingFindings = disclosureFindingLimit - disclosureSiblingDisplacement.length
    const compareSiblings = remainingFindings > 0 &&
      captureDisclosureSiblings?.(element, { visibleRect, structuralSelector, seen })
    element.open = true
    if (compareSiblings) disclosureSiblingDisplacement.push(...compareSiblings().slice(0, remainingFindings))
    const { reviewSignals, truncated: probeTruncated } = probe({ selector: trace.selector, limit: elementLimit })
    addStep(element, trace, {
      ...disclosureStep(element, 'expanded'),
      scrollRegions: reviewSignals.scrollRegions,
      probeTruncated,
    })
  }
  const restoreDisclosure = () => {
    const { element, trace, initialOpen } = activeDisclosures.pop()
    element.open = initialOpen
    if (!initialOpen) addStep(element, trace, disclosureStep(element, 'collapsed'))
    addStep(element, trace, { ...disclosureStep(element, 'restored'), restored: element.open === initialOpen })
  }

  const fieldStep = (element, state) => {
    const { valid, valueMissing, typeMismatch, patternMismatch, tooLong, tooShort } = element.validity
    return {
      state,
      rect: rect(element),
      focused: document.activeElement === element,
      empty: element.value === '',
      validity: { valid, valueMissing, typeMismatch, patternMismatch, tooLong, tooShort },
    }
  }
  const exerciseField = (element, trace) => {
    const previousFocus = document.activeElement
    addStep(element, trace, fieldStep(element, 'initial'))
    const sample = value => element.maxLength < 0 ? value : value.slice(0, element.maxLength)
    try {
      element.focus({ preventScroll: true })
      addStep(element, trace, fieldStep(element, 'focused'))
      if (document.activeElement !== element) {
        skip('focus-unavailable')
        return
      }
      const email = trace.kind === 'email'
      element.value = sample('x')
      addStep(element, trace, fieldStep(element, email ? 'invalid' : 'partial'))
      element.value = sample(email ? 'x@y.test' : 'example')
      addStep(element, trace, fieldStep(element, 'corrected'))
      element.value = ''
      addStep(element, trace, fieldStep(element, 'cleared'))
    } finally {
      element.value = ''
      if (document.activeElement === element && previousFocus !== element) {
        element.blur()
        previousFocus?.focus?.({ preventScroll: true })
      }
      addStep(element, trace, {
        ...fieldStep(element, 'restored'),
        restored: element.value === '' && document.activeElement === previousFocus,
      })
    }
  }

  const kindOf = element => {
    if (element instanceof HTMLDetailsElement) return 'details'
    if (element instanceof HTMLTextAreaElement) return 'textarea'
    if (element instanceof HTMLInputElement) {
      if (element.type === 'text' || element.type === 'email') return element.type
      return 'unsupported-input'
    }
    return null
  }
  const unavailable = (element, kind) => {
    if (kind === 'unsupported-input') return kind
    const disclosure = kind === 'details'
    const focusTarget = (disclosure && summary(element)) || element
    if (!visibleRect(focusTarget)) return 'not-visible'
    if (element.matches(':disabled') || focusTarget.closest('[inert], [aria-disabled="true"]')) return 'disabled'
    if (disclosure) return element.getAttribute('name') ? 'named-details' : null
    if (element.readOnly) return 'read-only'
    if (element.value !== '') return 'prefilled'
    return null
  }

  const seen = new WeakSet()
  scan: for (const scope of scopes) {
    if (seen.has(scope)) continue
    const walker = document.createTreeWalker(scope, NodeFilter.SHOW_ELEMENT)
    for (let element = scope; element; element = walker.nextNode()) {
      if (seen.has(element)) continue
      if (elements.length === elementLimit) {
        truncated = true
        break scan
      }
      seen.add(element)
      elements.push(element)
    }
  }

  try {
    for (const element of elements) {
      while (activeDisclosures.length && !activeDisclosures.at(-1).element.contains(element)) {
        restoreDisclosure()
      }
      const kind = kindOf(element)
      if (!kind) continue
      const reason = unavailable(element, kind)
      if (reason) {
        skip(reason)
      } else if (traces.length === traceLimit) {
        skip('trace-limit')
        truncated = true
      } else {
        const trace = addTrace(element, kind)
        if (kind === 'details') expand(element, trace)
        else exerciseField(element, trace)
      }
    }
  } finally {
    while (activeDisclosures.length) restoreDisclosure()
  }
  return {
    traces, skipped, truncated, limitations, inspected: elements.length, elementLimit, traceLimit,
    geometryTolerance, geometryChangeLimit, disclosureSiblingDisplacement,
  }
}

module.exports = { exploreStates }
