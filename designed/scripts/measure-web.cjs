#!/usr/bin/env node

const fs = require('node:fs/promises')
const { existsSync } = require('node:fs')
const { createRequire } = require('node:module')
const path = require('node:path')
const { setTimeout: delay } = require('node:timers/promises')
const { exploreStates } = require('./explore-web-states.cjs')
const { captureDisclosureSiblings, collectGridSamples, compareGridSamples } = require('./flow-geometry.cjs')
const { collectTextContrast, compareThemeContrast, contrastRegressions } = require('./text-contrast.cjs')
const { measureCarouselContrast, measureVideoContrast } = require('./carousel-contrast.cjs')
const { validTaskGeometry, measureTaskGeometry } = require('./task-geometry.cjs')
const { collectMotion, compareReducedMotion, measureTooltipTiming, scrollMotionEvidence } = require('./motion-evidence.cjs')

const DEFAULT_SIZES = '320x640,768x1024,1280x800'
const FIXTURE_ORIGIN = 'http://designed.invalid'
const NAVIGATION_TIMEOUT = 15_000
const MEASUREMENT_TIMEOUT = 5_000
const PRIMARY_ACTION_TOLERANCE = 2

const help = `Usage: node measure-web.cjs [options] <local HTML file or HTTP(S) URL>

Run the Designed probe in fresh Chromium contexts. Use trusted inputs.
The command writes JSON to stdout and errors to stderr.

  --sizes <WxH,...>             Default: ${DEFAULT_SIZES}
  --scheme <light|dark|both>    Default: light
  --selector <CSS selector>    Limit findings to this scope
  --min-target <CSS pixels>    Default: 24
  --limit <count>              Default: 500 inspected elements
  --wait-for <CSS selector>    Wait for a visible element before measuring
  --task-geometry <JSON>       Sample named container, decision, action, feedback or recovery selectors
  --primary-selector <CSS>     Identify one visible action or action slot in both states
  --compare-with <file|URL>    Measure the second state at the same sizes and schemes
  --explore-states             Explore native states in a trusted local .html or .htm fixture
  --hover-selector <CSS>       Measure one target before and during hover in a trusted local HTML fixture
  --tooltip-trigger <CSS>      Time a CSS tooltip on hover in a trusted local HTML fixture
  --motion-check               Compare CSS motion preferences in a trusted local HTML fixture
  --executable <path>          Use an installed Chromium or Chrome binary
  -h, --help                   Show this help

Local fixtures use an offline HTTP origin. Relative assets may load from
the fixture's directory and its subdirectories. Remote pages use live networking.
State exploration, hover, tooltip and motion checks disable page JavaScript.
State exploration cannot be combined with --compare-with.
Playwright or playwright-core and a compatible browser must already be installed.
`

class RunnerError extends Error {}

function parse(args) {
  const known = new Set([
    'sizes', 'scheme', 'selector', 'min-target', 'limit', 'wait-for', 'executable',
    'primary-selector', 'compare-with', 'explore-states', 'hover-selector', 'task-geometry',
    'tooltip-trigger', 'motion-check',
  ])
  const options = Object.create(null)
  let input
  let positionalOnly = false

  for (let index = 0; index < args.length; index += 1) {
    const argument = args[index]
    if (!positionalOnly && argument === '--') {
      positionalOnly = true
    } else if (!positionalOnly && argument.startsWith('-')) {
      if (argument === '-h' || argument === '--help') return { help: true }

      const equals = argument.indexOf('=')
      const name = argument.slice(2, equals < 0 ? undefined : equals)
      if (!argument.startsWith('--') || !known.has(name)) {
        throw new RunnerError('Unknown option. See --help.')
      }
      if (Object.hasOwn(options, name)) throw new RunnerError(`Use --${name} only once.`)

      if (name === 'explore-states' || name === 'motion-check') {
        if (equals >= 0) throw new RunnerError(`Use --${name} without a value.`)
        options[name] = true
        continue
      }

      const value = equals < 0 ? args[++index] : argument.slice(equals + 1)
      if (!value?.trim() || (equals < 0 && value.startsWith('--'))) {
        throw new RunnerError(`Provide a value for --${name}.`)
      }
      options[name] = value
    } else {
      if (input) throw new RunnerError('Provide exactly one local file or HTTP(S) URL.')
      input = argument
    }
  }
  if (!input?.trim()) throw new RunnerError('Provide a local file or HTTP(S) URL. See --help.')

  const sizes = (options.sizes ?? DEFAULT_SIZES).split(',').map(size => {
    const match = /^(\d+)x(\d+)$/.exec(size.trim())
    const dimensions = match?.slice(1).map(Number)
    if (!dimensions?.every(value => value >= 1 && value <= 10_000)) {
      throw new RunnerError('Use --sizes WxH,... with dimensions from 1 to 10000.')
    }
    const [width, height] = dimensions
    return { width, height }
  })
  const scheme = options.scheme ?? 'light'
  if (!['light', 'dark', 'both'].includes(scheme)) {
    throw new RunnerError('Use --scheme light, dark, or both.')
  }
  const minTarget = options['min-target'] === undefined ? undefined : Number(options['min-target'])
  if (minTarget !== undefined && (!Number.isFinite(minTarget) || minTarget < 0)) {
    throw new RunnerError('Use a nonnegative number for --min-target.')
  }
  const limit = options.limit === undefined ? undefined : Number(options.limit)
  if (limit !== undefined && (!Number.isSafeInteger(limit) || limit < 1)) {
    throw new RunnerError('Use a positive integer for --limit.')
  }
  let taskGeometry
  if (options['task-geometry']) {
    try {
      taskGeometry = JSON.parse(options['task-geometry'])
    } catch {
      throw new RunnerError('Use a JSON selector object for --task-geometry.')
    }
    if (!validTaskGeometry(taskGeometry)) {
      throw new RunnerError('--task-geometry requires a container and at least one task selector.')
    }
  }
  const primarySelector = options['primary-selector']
  const compareWith = options['compare-with']
  const explore = options['explore-states']
  if (explore && (/^https?:/i.test(input.trimStart()) || !/\.html?$/i.test(input))) {
    throw new RunnerError('--explore-states requires a local HTML fixture.')
  }
  if (explore && (primarySelector || compareWith)) {
    throw new RunnerError('--explore-states cannot be combined with --primary-selector or --compare-with.')
  }
  const hoverSelector = options['hover-selector']
  if (hoverSelector && (/^https?:/i.test(input.trimStart()) || !/\.html?$/i.test(input))) {
    throw new RunnerError('--hover-selector requires a local HTML fixture.')
  }
  if (hoverSelector && compareWith) {
    throw new RunnerError('--hover-selector cannot be combined with --compare-with.')
  }
  const tooltipTrigger = options['tooltip-trigger']
  const motionCheck = options['motion-check']
  for (const [name, enabled] of [['tooltip-trigger', tooltipTrigger], ['motion-check', motionCheck]]) {
    if (!enabled) continue
    if (/^https?:/i.test(input.trimStart()) || !/\.html?$/i.test(input)) {
      throw new RunnerError(`--${name} requires a local HTML fixture.`)
    }
    if (compareWith || explore) {
      throw new RunnerError(`--${name} cannot be combined with --compare-with or --explore-states.`)
    }
  }
  if (Boolean(primarySelector) !== Boolean(compareWith)) {
    throw new RunnerError('Use --primary-selector and --compare-with together.')
  }

  return {
    input, sizes, schemes: scheme === 'both' ? ['light', 'dark'] : [scheme],
    probeOptions: { selector: options.selector, minTarget, limit, primarySelector },
    compareWith, explore, hoverSelector, taskGeometry, tooltipTrigger, motionCheck,
    compareAcrossWidths: new Set(sizes.map(({ width }) => width)).size > 1,
    waitFor: options['wait-for'],
    executablePath: options.executable && path.resolve(options.executable),
  }
}

function loadChromium() {
  const fromCwd = createRequire(path.join(process.cwd(), '_designed.cjs'))
  const loaders = [fromCwd, require]
  const binDir = path.dirname(process.execPath)
  const globalRoots = [path.resolve(binDir, '../lib/node_modules'), path.join(binDir, 'node_modules')]
  const modules = ['playwright', 'playwright-core']
  try {
    for (const load of loaders) {
      for (const name of modules) {
        if (load.resolve.paths(name)?.some(root => existsSync(path.join(root, name, 'package.json')))) {
          return load(name).chromium
        }
      }
    }
    for (const root of globalRoots) {
      for (const name of modules) {
        const entry = path.join(root, name)
        if (existsSync(path.join(entry, 'package.json'))) return require(entry).chromium
      }
    }
  } catch {
    throw new RunnerError('Could not load the installed Playwright package.')
  }
  throw new RunnerError('Playwright or playwright-core is required. See --help.')
}

async function attempt(message, operation) {
  try {
    return await operation()
  } catch {
    throw new RunnerError(message)
  }
}

function withDeadline(operation, milliseconds) {
  let timer
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error('Timed out')), milliseconds)
  })
  return Promise.race([operation, timeout]).finally(() => clearTimeout(timer))
}

async function fixtureFile(root, name) {
  const file = await fs.realpath(path.resolve(root, name))
  const relative = path.relative(root, file)
  if (relative === '..' || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative)) {
    throw new Error('Path is outside fixture directory')
  }
  if (!(await fs.stat(file)).isFile()) throw new Error('Path is not a file')
  return file
}

async function resolveInput(input) {
  if (/^https?:\/\//i.test(input)) {
    return attempt('Use a valid HTTP(S) URL.', () => ({ url: new URL(input).href }))
  }

  return attempt('Could not read the local fixture in its directory.', async () => {
    const absolute = path.resolve(input)
    const root = await fs.realpath(path.dirname(absolute))
    const name = path.basename(absolute)
    await fixtureFile(root, name)
    return { root, url: `${FIXTURE_ORIGIN}/${encodeURIComponent(name)}` }
  })
}

async function routeFixture(context, source, explore) {
  let documentServed = false
  const assetTypes = new Set(['stylesheet', 'image', 'font', 'media'])
  const fixturePolicy = [
    "sandbox allow-same-origin", "default-src 'none'", "script-src 'none'",
    "frame-src 'none'", "object-src 'none'", "form-action 'none'", "base-uri 'none'",
    "style-src 'self' 'unsafe-inline'", "img-src 'self' data:", "font-src 'self' data:",
    "media-src 'self' data:",
  ].join('; ')
  await context.route('**/*', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.origin !== FIXTURE_ORIGIN || !['GET', 'HEAD'].includes(request.method())) {
      await route.abort()
      return
    }
    const documentRequest = request.resourceType() === 'document'
    if (explore) {
      if (documentRequest ? documentServed || url.href !== source.url : !assetTypes.has(request.resourceType())) {
        await route.abort()
        return
      }
      if (documentRequest) documentServed = true
    }
    try {
      const file = await fixtureFile(source.root, `.${decodeURIComponent(url.pathname)}`)
      const headers = explore && documentRequest ? { 'content-security-policy': fixturePolicy } : undefined
      await route.fulfill({ path: file, headers })
    } catch {
      await route.abort()
    }
  })
}

async function waitForFixtureLayout(page) {
  await page.waitForLoadState('load', { timeout: NAVIGATION_TIMEOUT })
  const deadline = Date.now() + 2_000
  do {
    // A synchronous layout read starts any font loads needed for the fixture.
    // The isolated browser may suppress callbacks scheduled by the page.
    const loaded = await withDeadline(page.evaluate(() => {
      document.documentElement.getBoundingClientRect()
      return document.fonts.status === 'loaded'
    }), MEASUREMENT_TIMEOUT)
    if (loaded) return true
    await delay(50)
  } while (Date.now() < deadline)
  return false
}

async function measure(browser, source, options, viewport, scheme, expression, explorationExpression) {
  const isolated = options.explore || options.hoverSelector || options.tooltipTrigger || options.motionCheck
  const context = await attempt('Could not create the Chromium context.', () => browser.newContext({
    viewport,
    colorScheme: scheme,
    offline: Boolean(source.root),
    ...(options.motionCheck && { reducedMotion: 'no-preference' }),
    serviceWorkers: source.root ? 'block' : 'allow',
    ...(isolated && { javaScriptEnabled: false, acceptDownloads: false }),
  }))
  try {
    if (source.root) await routeFixture(context, source, isolated)
    const page = await context.newPage()
    const response = await attempt('Navigation failed or timed out.', () => page.goto(source.url, {
      waitUntil: 'domcontentloaded',
      timeout: NAVIGATION_TIMEOUT,
    }))
    if (options.waitFor) {
      await attempt('The --wait-for selector was invalid or did not become visible.', () =>
        page.waitForSelector(`css=${options.waitFor}`, { state: 'visible', timeout: NAVIGATION_TIMEOUT }))
    }
    const fontsReady = await attempt('The page did not reach a measurement frame.', () =>
      isolated ? waitForFixtureLayout(page) :
      withDeadline(page.evaluate(async () => {
        await Promise.race([document.fonts.ready, new Promise(resolve => setTimeout(resolve, 2_000))])
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))
        return document.fonts.status === 'loaded'
      }), MEASUREMENT_TIMEOUT))
    const motion = await withDeadline(page.evaluate(collectMotion, options.probeOptions), MEASUREMENT_TIMEOUT)
      .catch(() => null)
    const reducedMotion = options.motionCheck ?
      await compareMotionPreference(page, options.probeOptions, motion) : unverified('motion-check-not-requested')
    const result = await attempt('The probe failed. The scope selector must be valid and match an element.', () =>
      withDeadline(page.evaluate(expression), MEASUREMENT_TIMEOUT))
    if (options.taskGeometry) {
      result.taskGeometry = await withDeadline(
        page.evaluate(measureTaskGeometry, options.taskGeometry), MEASUREMENT_TIMEOUT)
        .catch(() => unverified('task-geometry-measurement-unavailable'))
    }
    if (result.reviewSignals) {
      result.reviewSignals.scrollDrivenAnimation = motion ? scrollMotionEvidence(motion) :
        unverified('animation-snapshot-unavailable')
      result.reviewSignals.reducedMotion = reducedMotion
      result.reviewSignals.videoOverlayContrast = await withDeadline(
        measureVideoContrast(page, options.probeOptions), MEASUREMENT_TIMEOUT)
        .catch(() => [{ status: 'unverified', reason: 'video-contrast-measurement-unavailable' }])
      result.reviewSignals.carouselControlContrast = await withDeadline(
        measureCarouselContrast(page, options.probeOptions), MEASUREMENT_TIMEOUT)
        .catch(() => [{ status: 'unverified', reason: 'contrast-measurement-unavailable' }])
    }
    if (explorationExpression) {
      result.stateExploration = await attempt('Native fixture state exploration failed or timed out.', async () => {
        const evidence = await withDeadline(page.evaluate(explorationExpression), MEASUREMENT_TIMEOUT)
        if (page.url() !== source.url) throw new Error('The fixture document changed')
        return evidence
      })
      result.reviewSignals.disclosureSiblingDisplacement = result.stateExploration.disclosureSiblingDisplacement
      delete result.stateExploration.disclosureSiblingDisplacement
    }
    if (result.reviewSignals && options.compareAcrossWidths) {
      result.responsiveGridSamples = await withDeadline(
        page.evaluate(collectGridSamples, options.probeOptions), MEASUREMENT_TIMEOUT).catch(() => null)
    }
    if (result.reviewSignals && options.schemes.length === 2) {
      result.themeContrastSamples = await withDeadline(
        page.evaluate(collectTextContrast, options.probeOptions), MEASUREMENT_TIMEOUT).catch(() => null)
    }
    if (result.reviewSignals && options.hoverSelector) {
      const hover = await withDeadline(
        measureHoverTarget(page, options.hoverSelector, options.probeOptions), MEASUREMENT_TIMEOUT)
        .catch(() => ({ drift: [unverified('hover-measurement-unavailable')], contrast: [] }))
      result.reviewSignals.hoverTargetDrift = hover.drift
      result.reviewSignals.siblingHoverContrastLoss = hover.contrast
    }
    if (result.reviewSignals) {
      result.reviewSignals.tooltipTiming = options.tooltipTrigger ?
        await withDeadline(measureTooltipTiming(page, options.tooltipTrigger, options.probeOptions.selector),
          MEASUREMENT_TIMEOUT).catch(() => unverified('tooltip-measurement-unavailable')) :
        unverified('tooltip-trigger-not-requested')
    }
    return {
      ...result,
      scheme,
      requestedWidth: viewport.width,
      requestedHeight: viewport.height,
      httpStatus: source.root ? null : response?.status() ?? null,
      fontsReady,
    }
  } finally {
    await context.close()
  }
}

const unverified = reason => ({ status: 'unverified', reason })

async function compareMotionPreference(page, probeOptions, normal) {
  if (!normal) return unverified('animation-snapshot-unavailable')
  try {
    await page.emulateMedia({ reducedMotion: 'reduce' })
    const reduced = await withDeadline(page.evaluate(collectMotion, probeOptions), MEASUREMENT_TIMEOUT)
    return compareReducedMotion(normal, reduced)
  } catch {
    return unverified('reduced-motion-snapshot-unavailable')
  } finally {
    await page.emulateMedia({ reducedMotion: 'no-preference' })
  }
}
const sameViewport = (initial, comparison) => ['width', 'height', 'scrollX', 'scrollY', 'devicePixelRatio'].every(key =>
  initial.viewport[key] === comparison.viewport[key])
const round = number => Math.round(number * 100) / 100
const displacement = (before, after) => {
  const x = round(after.x - before.x)
  const y = round(after.y - before.y)
  return { x, y, distance: round(Math.hypot(x, y)) }
}

function actionSample(run) {
  if (!run) return unverified('measurement-unavailable')
  if (run.httpStatus >= 400) return unverified('http-error')
  if (!run.fontsReady) return unverified('fonts-pending')
  return run.primaryAction
}

function comparePrimaryActions(initial, comparison) {
  const first = actionSample(initial)
  const second = actionSample(comparison)
  const result = { status: 'unverified', tolerance: PRIMARY_ACTION_TOLERANCE, first, second }
  if (first.status !== 'measured' || second.status !== 'measured') return result
  if (!sameViewport(initial, comparison)) return { ...result, reason: 'viewport-mismatch' }
  const delta = displacement(first.rect, second.rect)
  return {
    ...result,
    status: delta.distance > PRIMARY_ACTION_TOLERANCE ? 'shifted' : 'stable',
    delta,
  }
}

function compareOnboardingAction(initial, comparison, position) {
  if (position.status === 'unverified') return unverified(position.reason ||
    [position.first, position.second].find(sample => sample.status === 'unverified')?.reason ||
    'action-unavailable')
  if (JSON.stringify(initial.primaryScrollOffsets) !== JSON.stringify(comparison.primaryScrollOffsets)) {
    return unverified('scroll-position-mismatch')
  }
  const before = position.first.rect
  const after = position.second.rect
  const width = round(after.width - before.width)
  const height = round(after.height - before.height)
  return {
    status: Math.max(position.delta.distance, Math.abs(width), Math.abs(height)) > PRIMARY_ACTION_TOLERANCE ?
      'shifted' : 'stable',
    tolerance: PRIMARY_ACTION_TOLERANCE, before, after,
    delta: { ...position.delta, width, height },
  }
}

function hoverGeometry({ selector, scope, pointer }) {
  const pointHits = (element, point) => element.contains(document.elementFromPoint(point.x, point.y))
  const roots = scope ? [...document.querySelectorAll(scope)] : [document.body]
  const matches = [...document.querySelectorAll(selector)].filter(element => roots.some(root => root.contains(element)))
  if (matches.length !== 1) return { reason: 'hover-target-missing-or-ambiguous' }
  const [element] = matches
  const rect = element.getBoundingClientRect()
  if (!element.matches('button, a[href], input[type=button], input[type=submit], [role~=button], [role~=link]') ||
      element.closest(':disabled, [aria-disabled=true], [inert], [aria-hidden=true]') ||
      !element.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) ||
      rect.width < 8 || rect.height < 8 ||
      (!pointer && (rect.left < 0 || rect.top < 0 || rect.right > innerWidth || rect.bottom > innerHeight))) {
    return { reason: 'hover-target-not-available' }
  }

  const center = { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 }
  if (!pointer && !pointHits(element, center)) return { reason: 'hover-target-center-occluded' }
  const parts = []
  for (let node = element; node.parentElement; node = node.parentElement) {
    const index = Array.prototype.indexOf.call(node.parentElement.children, node) + 1
    parts.unshift(' > :nth-child(' + index + ')')
  }
  const neutralPoint = [
    { x: 1, y: 1 }, { x: innerWidth - 2, y: 1 },
    { x: 1, y: innerHeight - 2 }, { x: innerWidth - 2, y: innerHeight - 2 },
  ].find(point => !pointHits(element, point))
  const box = Object.fromEntries(['x', 'y', 'width', 'height'].map(key => [key, Math.round(rect[key] * 100) / 100]))
  const scroll = [window.scrollX, window.scrollY]
  for (let node = element.parentElement; node; node = node.parentElement) {
    if (node.scrollLeft || node.scrollTop) scroll.push(node.scrollLeft, node.scrollTop)
  }
  return {
    selector: ':root' + parts.join(''), center, neutralPoint, box, scroll,
    hovered: element.matches(':hover'), hits: pointer ? pointHits(element, pointer) : undefined,
  }
}

async function measureHoverTarget(page, selector, probeOptions) {
  const scope = probeOptions.selector
  const contrast = new Map()
  const result = drift => ({ drift, contrast: [...contrast.values()] })
  const initial = await page.evaluate(hoverGeometry, { selector, scope })
  if (initial.reason || !initial.neutralPoint) return result([unverified(initial.reason || 'no-neutral-pointer-position')])
  await page.mouse.move(initial.neutralPoint.x, initial.neutralPoint.y)
  await delay(80)
  const before = await page.evaluate(hoverGeometry, { selector, scope })
  if (before.reason || before.hovered) return result([unverified(before.reason || 'hover-baseline-unavailable')])
  const contrastOptions = { ...probeOptions, hoverTarget: before.selector }
  const baseline = await page.evaluate(collectTextContrast, { ...contrastOptions, baseline: true })
  await page.mouse.move(before.center.x, before.center.y)
  const samples = []
  for (const interval of [0, 32, 64, 96, 160, 240]) {
    if (interval) await delay(interval)
    const sample = await page.evaluate(hoverGeometry, { selector, scope, pointer: before.center })
    samples.push(sample)
    if (baseline.length && sample.hovered && sample.selector === before.selector &&
        JSON.stringify(sample.scroll) === JSON.stringify(before.scroll)) {
      const changed = await page.evaluate(collectTextContrast, contrastOptions)
      for (const item of contrastRegressions(baseline, changed)) {
        const previous = contrast.get(item.selector)
        if ((!previous && contrast.size < 25) || (previous && previous.afterRatio > item.afterRatio)) {
          contrast.set(item.selector, item)
        }
      }
    }
  }
  const observed = samples.filter(sample => !sample.reason && sample.selector === before.selector &&
    JSON.stringify(sample.scroll) === JSON.stringify(before.scroll))
  if (!observed.length) return result([unverified('hover-state-not-comparable')])
  let largest
  for (const { box } of observed) {
    const delta = displacement(before.box, box)
    const width = round(box.width - before.box.width)
    const height = round(box.height - before.box.height)
    const change = Math.max(delta.distance, Math.abs(width), Math.abs(height))
    if (!largest || largest.change < change) largest = { box, delta, width, height, change }
  }
  const pointerMiss = observed.some(sample => sample.hits === false)
  if (!pointerMiss && !observed.some(sample => sample.hovered)) return result([unverified('hover-state-not-observed')])
  if (!pointerMiss && largest.change <= PRIMARY_ACTION_TOLERANCE) return result([])
  return result([{
    selector: before.selector, status: 'shifted', before: before.box, after: largest.box, pointerMiss,
    tolerance: PRIMARY_ACTION_TOLERANCE,
    delta: { ...largest.delta, width: largest.width, height: largest.height },
  }])
}

function compareButtonNeighbors(initial, comparison) {
  for (const run of [initial, comparison]) {
    const action = actionSample(run)
    if (action.status !== 'measured') return unverified(action.reason)
    if (run.primaryNeighbors.status !== 'measured') return unverified(run.primaryNeighbors.reason)
  }
  if (!sameViewport(initial, comparison)) return unverified('viewport-mismatch')
  const before = initial.primaryNeighbors
  const after = comparison.primaryNeighbors
  const sameGroup = ['groupSelector', 'actionSelector', 'groupChildCount'].every(key => before[key] === after[key])
  const sameNeighbors = before.neighbors.length === after.neighbors.length && before.neighbors.every((entry, index) =>
    entry.selector === after.neighbors[index].selector && entry.kind === after.neighbors[index].kind)
  if (!sameGroup || !sameNeighbors) return unverified('neighbor-structure-mismatch')
  if (JSON.stringify(before.scrollOffsets) !== JSON.stringify(after.scrollOffsets)) return unverified('scroll-position-mismatch')
  const shifts = []
  for (const [index, entry] of before.neighbors.entries()) {
    const next = after.neighbors[index]
    const delta = displacement(entry.rect, next.rect)
    if (delta.distance > PRIMARY_ACTION_TOLERANCE) {
      shifts.push({ selector: entry.selector, before: entry.rect, after: next.rect, delta })
    }
  }
  return {
    status: shifts.length ? 'shifted' : 'stable',
    tolerance: PRIMARY_ACTION_TOLERANCE,
    groupSelector: before.groupSelector,
    actionSelector: before.actionSelector,
    compared: before.neighbors.length,
    shifts,
  }
}

function compareCornerActions(runs, schemes) {
  const limit = 25
  const key = sample => [sample.cardSelector, sample.anchorSelector, sample.mediaSelector, sample.selector,
    sample.kind, sample.role].join('|')
  for (const scheme of schemes) {
    const byWidth = runs.filter(run => run.scheme === scheme).sort((before, after) =>
      before.viewport.width - after.viewport.width)
    for (let index = 1; index < byWidth.length; index += 1) {
      const before = byWidth[index - 1]
      const after = byWidth[index]
      if (before.viewport.width === after.viewport.width) continue
      const previous = new Map((before.cornerSamples || []).map(sample => [key(sample), sample]))
      for (const next of after.cornerSamples || []) {
        const findings = after.reviewSignals.cornerActionDrift
        if (findings.length >= limit) break
        const first = previous.get(key(next))
        if (!first || Math.abs(first.mediaWidth - next.mediaWidth) < 8) continue
        const score = ({ insets }) =>
          Math.min(Math.abs(insets.left), Math.abs(insets.right)) + Math.min(Math.abs(insets.top), Math.abs(insets.bottom))
        const anchor = score(first) <= score(next) ? first : next
        const x = Math.abs(anchor.insets.left) < Math.abs(anchor.insets.right) ? 'left' : 'right'
        const y = Math.abs(anchor.insets.top) < Math.abs(anchor.insets.bottom) ? 'top' : 'bottom'
        if (Math.abs(anchor.insets[x]) > 28 || Math.abs(anchor.insets[y]) > 28) continue
        const dx = Math.round((next.insets[x] - first.insets[x]) * 100) / 100
        const dy = Math.round((next.insets[y] - first.insets[y]) * 100) / 100
        if (Math.max(Math.abs(dx), Math.abs(dy)) <= 6) continue
        findings.push({
          selector: next.selector, cardSelector: next.cardSelector, mediaSelector: next.mediaSelector,
          corner: y + '-' + x, beforeWidth: before.viewport.width, afterWidth: after.viewport.width,
          before: { horizontal: first.insets[x], vertical: first.insets[y] },
          after: { horizontal: next.insets[x], vertical: next.insets[y] },
          delta: { horizontal: dx, vertical: dy },
        })
      }
    }
  }
  for (const run of runs) delete run.cornerSamples
}

async function main() {
  const options = parse(process.argv.slice(2))
  if (options.help) {
    process.stdout.write(help)
    return
  }
  const source = await resolveInput(options.input)
  const comparison = options.compareWith && await resolveInput(options.compareWith)
  const probe = await attempt('Could not read the sibling probe.js.', () =>
    fs.readFile(path.join(__dirname, 'probe.js'), 'utf8'))
  const expression = probeOptions => `(${probe.trim()})(${JSON.stringify(probeOptions)})`
  const initialExpression = expression({
    ...options.probeOptions, compareNeighbors: Boolean(comparison),
    compareCorners: options.compareAcrossWidths,
  })
  const explorationExpression = options.explore &&
    `(${exploreStates})(${probe.trim()}, ${JSON.stringify(options.probeOptions)}, ${captureDisclosureSiblings})`
  const comparisonExpression = comparison && expression({
    primaryOnly: true, compareNeighbors: true, primarySelector: options.probeOptions.primarySelector,
  })
  const chromium = loadChromium()
  const bundled = chromium.executablePath()
  const executablePath = options.executablePath ?? (existsSync(bundled) ? bundled : undefined)
  const browser = await attempt('Could not launch Chromium. Check the installed browser or use --executable.', () =>
    chromium.launch({ executablePath, headless: true, timeout: NAVIGATION_TIMEOUT }))

  const runs = []
  try {
    for (const viewport of options.sizes) {
      for (const scheme of options.schemes) {
        const run = await measure(browser, source, options, viewport, scheme, initialExpression, explorationExpression)
        if (comparison) {
          const second = await measure(browser, comparison, options, viewport, scheme, comparisonExpression)
            .catch(() => null)
          run.primaryActionComparison = comparePrimaryActions(run, second)
          run.reviewSignals.onboardingActionDrift = compareOnboardingAction(run, second, run.primaryActionComparison)
          run.reviewSignals.buttonNeighborShift = compareButtonNeighbors(run, second)
          delete run.primaryAction
          delete run.primaryNeighbors
          delete run.primaryScrollOffsets
        }
        runs.push(run)
      }
    }
  } finally {
    await browser.close()
  }
  compareCornerActions(runs, options.schemes)
  compareGridSamples(runs)
  if (options.schemes.length === 2) compareThemeContrast(runs)
  process.stdout.write(`${JSON.stringify({ runs }, null, 2)}\n`)
}

if (require.main === module) {
  main().catch(error => {
    const message = error instanceof RunnerError ? error.message : 'Could not complete the measurement.'
    process.stderr.write(`measure-web: ${message}\n`)
    process.exitCode = 1
  })
}

module.exports = { loadChromium, resolveInput, routeFixture }
