const { setTimeout: delay } = require('node:timers/promises')

function collectMotion({ selector, limit = 500 }) {
  const roots = selector ? [...document.querySelectorAll(selector)] : [document.body]
  const inspected = new Set()
  let truncated = false
  for (const root of roots) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT)
    for (let element = walker.currentNode; element; element = walker.nextNode()) {
      if (inspected.has(element)) continue
      if (inspected.size === limit) {
        truncated = true
        break
      }
      inspected.add(element)
    }
    if (truncated) break
  }
  const path = element => {
    const parts = []
    for (let node = element; node.parentElement; node = node.parentElement) {
      parts.unshift(Array.prototype.indexOf.call(node.parentElement.children, node) + 1)
    }
    return ':root' + parts.map(index => ' > :nth-child(' + index + ')').join('')
  }
  const motionProperty = /^(transform|translate|rotate|scale|offsetDistance|offsetPath|offsetRotate|perspective|left|right|top|bottom|inset(?:Block|Inline)?(?:Start|End)?|width|height|margin(?:Top|Right|Bottom|Left)|padding(?:Top|Right|Bottom|Left))$/
  const samples = []
  const maximum = 50
  let examined = 0
  for (const animation of document.getAnimations()) {
    const target = animation.effect?.target
    if (!(target instanceof Element) || !inspected.has(target) || animation.effect.pseudoElement ||
        !target.checkVisibility({ checkVisibilityCSS: true })) continue
    const rect = target.getBoundingClientRect()
    let left = Math.max(rect.left, 0)
    let top = Math.max(rect.top, 0)
    let right = Math.min(rect.right, innerWidth)
    let bottom = Math.min(rect.bottom, innerHeight)
    for (let ancestor = target.parentElement; ancestor && ancestor !== document.scrollingElement &&
        right > left && bottom > top; ancestor = ancestor.parentElement) {
      const css = getComputedStyle(ancestor)
      if (css.display === 'contents' || css.display === 'inline') continue
      const checkX = css.overflowX !== 'visible'
      const checkY = css.overflowY !== 'visible'
      if (!checkX && !checkY) continue
      const bounds = ancestor.getBoundingClientRect()
      if (checkX) {
        left = Math.max(left, bounds.left + ancestor.clientLeft)
        right = Math.min(right, bounds.left + ancestor.clientLeft + ancestor.clientWidth)
      }
      if (checkY) {
        top = Math.max(top, bounds.top + ancestor.clientTop)
        bottom = Math.min(bottom, bounds.top + ancestor.clientTop + ancestor.clientHeight)
      }
    }
    if (right <= left || bottom <= top) continue
    if (examined++ >= maximum) break

    const timeline = animation.timeline
    const type = typeof ViewTimeline === 'function' && timeline instanceof ViewTimeline ? 'view' :
      typeof ScrollTimeline === 'function' && timeline instanceof ScrollTimeline ? 'scroll' : 'time'
    const keyframes = animation.effect.getKeyframes()
    const propertyNames = new Set(keyframes.flatMap(frame => Object.keys(frame)))
    const changing = [...propertyNames].filter(key =>
      !['offset', 'computedOffset', 'easing', 'composite'].includes(key) &&
      new Set(keyframes.map(frame => frame[key])).size > 1)
    const movement = changing.filter(property => motionProperty.test(property)).sort()
    const timing = animation.effect.getComputedTiming()
    const numeric = value => typeof value === 'number' && Number.isFinite(value) ? value : null
    const scrollProgress = type === 'time' ? {} : {
      axis: timeline.axis,
      timelineProgress: timeline.currentTime?.unit === 'percent' ? timeline.currentTime.value : null,
      effectProgress: timing.progress,
    }
    samples.push({
      selector: path(target), type, movement, opacityChanges: changing.includes('opacity'),
      playState: animation.playState, durationMs: type === 'time' ? numeric(timing.duration) : null,
      delayMs: type === 'time' ? numeric(timing.delay) : null, iterations: numeric(timing.iterations),
      ...scrollProgress,
    })
  }
  return {
    media: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'reduce' : 'no-preference',
    timelineSupported: typeof ScrollTimeline === 'function' || typeof ViewTimeline === 'function',
    truncated: truncated || examined > maximum,
    samples,
  }
}

function scrollMotionEvidence(snapshot) {
  if (!snapshot.timelineSupported) return { status: 'unverified', reason: 'scroll-timeline-api-unavailable' }
  return {
    status: 'measured', truncated: snapshot.truncated,
    samples: snapshot.samples.filter(({ type }) => type !== 'time'),
  }
}

function compareReducedMotion(normal, reduced) {
  if (normal.media !== 'no-preference' || reduced.media !== 'reduce') {
    return { status: 'unverified', reason: 'motion-preference-not-applied' }
  }
  const isActive = sample => !['idle', 'finished', 'paused'].includes(sample.playState)
  const needsReview = sample => isActive(sample) && sample.movement.length > 0 &&
    (sample.type !== 'time' || sample.iterations === null ||
      sample.durationMs * sample.iterations + Math.max(sample.delayMs, 0) >= 100)
  const first = normal.samples.filter(needsReview)
  const truncated = normal.truncated || reduced.truncated
  if (!first.length) return { status: 'unverified', reason: 'no-active-geometric-motion-observed', truncated }
  const second = reduced.samples.filter(sample => isActive(sample) && sample.movement.length > 0)
  return {
    status: 'measured', truncated,
    samples: first.map(before => {
      const remaining = second.filter(after => after.selector === before.selector)
      const status = remaining.some(needsReview) ? 'motion-persists' :
        remaining.length ? 'shortened' : truncated ? 'unverified' : 'no-matching-active-motion-observed'
      return { status, before, remaining }
    }),
  }
}

function tooltipState({ trigger, scope, pointer }) {
  const roots = scope ? [...document.querySelectorAll(scope)] : [document.body]
  const matches = [...document.querySelectorAll(trigger)].filter(element => roots.some(root => root.contains(element)))
  if (matches.length !== 1) return { reason: 'tooltip-trigger-missing-or-ambiguous' }
  const [element] = matches
  if (!element.matches('button, a[href], input, [role~=button], [role~=link], [tabindex]') ||
      element.closest(':disabled, [aria-disabled=true], [inert], [aria-hidden=true]')) {
    return { reason: 'tooltip-trigger-not-available' }
  }
  const rect = element.getBoundingClientRect()
  const center = { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 }
  const hit = point => element.contains(document.elementFromPoint(point.x, point.y))
  if (!pointer && (rect.width < 8 || rect.height < 8 || !hit(center) ||
      rect.left < 0 || rect.top < 0 || rect.right > innerWidth || rect.bottom > innerHeight)) {
    return { reason: 'tooltip-trigger-not-available' }
  }
  const ids = element.getAttribute('aria-describedby')?.trim().split(/\s+/) || []
  const tooltips = [...new Set(ids)].flatMap(id => {
    const nodes = id ? document.querySelectorAll('[id="' + CSS.escape(id) + '"]') : []
    return nodes.length === 1 && nodes[0].matches('[role~=tooltip]') ? [nodes[0]] : []
  })
  if (tooltips.length !== 1) return { reason: 'associated-tooltip-missing-or-ambiguous' }
  const [tooltip] = tooltips
  const tooltipRect = tooltip.getBoundingClientRect()
  let opacity = 1
  for (let node = tooltip; node && opacity >= 0.1; node = node.parentElement) {
    opacity *= Number(getComputedStyle(node).opacity)
  }
  const left = Math.max(0, tooltipRect.left)
  const right = Math.min(innerWidth, tooltipRect.right)
  const top = Math.max(0, tooltipRect.top)
  const bottom = Math.min(innerHeight, tooltipRect.bottom)
  const candidate = opacity >= 0.1 && tooltip.checkVisibility({ checkVisibilityCSS: true }) &&
    right > left && bottom > top ? {
      id: tooltip.id, x: Math.floor((left + right) / 2), y: Math.floor((top + bottom) / 2),
    } : null
  const neutral = [
    { x: 1, y: 1 }, { x: innerWidth - 2, y: 1 },
    { x: 1, y: innerHeight - 2 }, { x: innerWidth - 2, y: innerHeight - 2 },
  ].find(point => !hit(point))
  return {
    candidate, neutral, center, hovered: element.matches(':hover'),
    hasPointer: pointer ? hit(pointer) : undefined,
  }
}

// Chromium can hit-test clipped paint and elements with pointer-events:none without
// changing the fixture CSS or interfering with its native hover behavior.
async function tooltipIsExposed(session, candidate) {
  if (!candidate) return false
  const { id, x, y } = candidate
  const { backendNodeId } = await session.send('DOM.getNodeForLocation', {
    x, y, ignorePointerEventsNone: true,
  })
  const { object: { objectId } } = await session.send('DOM.resolveNode', { backendNodeId })
  if (!objectId) return false
  try {
    const { result } = await session.send('Runtime.callFunctionOn', {
      objectId,
      functionDeclaration: 'function (id) { return document.getElementById(id)?.contains(this) === true }',
      arguments: [{ value: id }],
      returnByValue: true,
    })
    return result.value === true
  } finally {
    await session.send('Runtime.releaseObject', { objectId })
  }
}

async function measureTooltipTiming(page, trigger, scope) {
  const unverified = reason => ({ status: 'unverified', reason })
  const initial = await page.evaluate(tooltipState, { trigger, scope })
  if (initial.reason || !initial.neutral) return unverified(initial.reason || 'no-neutral-pointer-position')
  const session = await page.context().newCDPSession(page)
  try {
    await page.mouse.move(initial.neutral.x, initial.neutral.y)
    await delay(80)
    const before = await page.evaluate(tooltipState, { trigger, scope })
    if (before.reason || before.hovered || await tooltipIsExposed(session, before.candidate)) {
      return unverified(before.reason || 'tooltip-hidden-baseline-unavailable')
    }
    const pointer = before.center
    const start = performance.now()
    await page.mouse.move(pointer.x, pointer.y)
    let previous = 0
    for (const offset of [0, 25, 50, 100, 200, 350, 500, 750, 1000, 1250]) {
      await delay(Math.max(0, offset - (performance.now() - start)))
      const state = await page.evaluate(tooltipState, { trigger, scope, pointer })
      const visible = await tooltipIsExposed(session, state.candidate)
      const elapsed = Math.ceil(performance.now() - start)
      if (state.reason || (!visible && (!state.hovered || !state.hasPointer))) {
        return unverified(state.reason || 'tooltip-hover-not-maintained')
      }
      if (visible) {
        return { status: 'measured', hoverOnsetWindowMs: { from: previous, to: elapsed } }
      }
      previous = elapsed
    }
    return { ...unverified('tooltip-not-observed-during-hover'), observedThroughMs: previous }
  } finally {
    await session.detach()
  }
}

module.exports = { collectMotion, compareReducedMotion, measureTooltipTiming, scrollMotionEvidence }
