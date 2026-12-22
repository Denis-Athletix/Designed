// Serialized into Chromium. Keep observations limited to structural selectors,
// native state, geometry, and the scroll-region fields emitted by the probe.
function exploreStates(probe, { selector, limit = 500 }) {
  const elementLimit = Math.min(limit, 500)
  const traceLimit = 12
  const root = document.documentElement
  const scopes = selector === undefined ? [document.body || root] : document.querySelectorAll(selector)
  const traces = []
  const skipped = {}
  const limitations = [
    'Trusted local fixture with JavaScript disabled and subframes blocked.',
    'Rendered light DOM only. Geometry does not establish pointer reachability or keyboard operation.',
    'Native properties and programmatic focus only. Synthetic values do not exercise input events or user-edit-only constraints.',
    'No submissions, custom interaction workflows, or product outcome verification.',
    'Expanded scroll regions are sampled once within the disclosure subtree.',
  ]
  const seen = new WeakSet()
  const paths = new WeakMap([[root, ':root']])
  const activeDisclosures = []
  let inspected = 0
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
  const rect = element => {
    const { x, y, width, height } = element.getBoundingClientRect()
    const round = value => Math.round(value * 100) / 100
    return { x: round(x), y: round(y), width: round(width), height: round(height) }
  }
  const summary = element => element.querySelector(':scope > summary')
  const visible = element => {
    if (element.checkVisibility && !element.checkVisibility({
      checkOpacity: true, checkVisibilityCSS: true, contentVisibilityAuto: true,
    })) return false
    const geometry = rect(element)
    if (!geometry.width || !geometry.height || getComputedStyle(element).visibility !== 'visible') return false
    for (let ancestor = element.parentElement; ancestor; ancestor = ancestor.parentElement) {
      const css = getComputedStyle(ancestor)
      if (css.contentVisibility === 'hidden' || Number(css.opacity) === 0) return false
      if (ancestor instanceof HTMLDetailsElement && !ancestor.open && !summary(ancestor)?.contains(element)) {
        return false
      }
    }
    return true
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
    trace.steps.push(disclosureStep(element, 'initial'))
    activeDisclosures.push({ element, trace, initialOpen })
    if (initialOpen) {
      element.open = false
      trace.steps.push(disclosureStep(element, 'collapsed'))
    }
    element.open = true
    const { reviewSignals, truncated: probeTruncated } = probe({ selector: trace.selector, limit: elementLimit })
    trace.steps.push({
      ...disclosureStep(element, 'expanded'),
      scrollRegions: reviewSignals.scrollRegions,
      probeTruncated,
    })
  }
  const restoreDisclosure = () => {
    const { element, trace, initialOpen } = activeDisclosures.pop()
    element.open = initialOpen
    if (!initialOpen) trace.steps.push(disclosureStep(element, 'collapsed'))
    trace.steps.push({ ...disclosureStep(element, 'restored'), restored: element.open === initialOpen })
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
    trace.steps.push(fieldStep(element, 'initial'))
    const sample = value => element.maxLength < 0 ? value : value.slice(0, element.maxLength)
    try {
      element.focus({ preventScroll: true })
      trace.steps.push(fieldStep(element, 'focused'))
      if (document.activeElement !== element) {
        skip('focus-unavailable')
        return
      }
      const email = trace.kind === 'email'
      element.value = sample('x')
      trace.steps.push(fieldStep(element, email ? 'invalid' : 'partial'))
      element.value = sample(email ? 'x@y.test' : 'example')
      trace.steps.push(fieldStep(element, 'corrected'))
      element.value = ''
      trace.steps.push(fieldStep(element, 'cleared'))
    } finally {
      element.value = ''
      if (document.activeElement === element && previousFocus !== element) {
        element.blur()
        previousFocus?.focus?.({ preventScroll: true })
      }
      trace.steps.push({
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
    if (!visible(focusTarget)) return 'not-visible'
    if (element.matches(':disabled') || focusTarget.closest('[inert], [aria-disabled="true"]')) return 'disabled'
    if (disclosure) return element.getAttribute('name') ? 'named-details' : null
    if (element.readOnly) return 'read-only'
    if (element.value !== '') return 'prefilled'
    return null
  }

  try {
    scan: for (const scope of scopes) {
      if (seen.has(scope)) continue
      const walker = document.createTreeWalker(scope, NodeFilter.SHOW_ELEMENT)
      for (let element = scope; element; element = walker.nextNode()) {
        if (seen.has(element)) continue
        if (inspected === elementLimit) {
          truncated = true
          break scan
        }
        seen.add(element)
        inspected++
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
    }
  } finally {
    while (activeDisclosures.length) restoreDisclosure()
  }
  return { traces, skipped, truncated, limitations, inspected, elementLimit, traceLimit }
}

module.exports = { exploreStates }
