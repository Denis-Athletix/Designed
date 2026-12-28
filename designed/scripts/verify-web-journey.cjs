#!/usr/bin/env node

const fs = require('node:fs/promises')
const net = require('node:net')
const path = require('node:path')
const { setTimeout: delay } = require('node:timers/promises')
const { parseArgs } = require('node:util')
const { loadChromium, resolveInput, routeFixture } = require('./measure-web.cjs')
const { validTaskGeometry, measureTaskGeometry } = require('./task-geometry.cjs')

const DEFAULT_SIZES = '390x844,1440x900'
const NAVIGATION_TIMEOUT = 15_000
const help = `Usage: node verify-web-journey.cjs [options] <journey.json> <local HTML file or loopback HTTP(S) URL>

Run a declarative journey against a trusted fixture or test server with disposable data.
Each viewport opens a fresh Chromium context. Use Playwright 1.48 or later.

  --sizes <WxH,...>          Default: ${DEFAULT_SIZES}. Up to eight distinct sizes.
  --timeout <ms>            Per-step timeout. Default: 3000. Range: 100–30000.
  --allow-origin <origin>   Allow another loopback origin, such as a local fixture API.
                           Repeat for multiple origins.
  --executable <path>       Use an installed Chromium or Chrome binary.
  --evidence-dir <path>     Create this new directory for marked steps and failure screenshots.
  -h, --help                Show this help.

The complete journey and locator format is in references/measurements.md.
Exit 0 means every declared step passed. Exit 1 means a journey failed.
Exit 2 means setup failed. Completed runs write a JSON report.
`

class ConfigurationError extends Error {}

const actions = new Map([
  ['click', 'none'], ['tap', 'none'], ['fill', 'string'], ['select', 'string'],
  ['check', 'none'], ['uncheck', 'none'], ['press', 'nonempty'], ['measure', 'geometry'],
])
const expectations = new Map([
  ['visible', 'none'], ['in-viewport', 'none'], ['hidden', 'none'], ['enabled', 'none'], ['disabled', 'none'],
  ['focused', 'none'], ['checked', 'none'], ['unchecked', 'none'],
  ['text', 'string'], ['value', 'string'], ['attribute', 'attribute'], ['count', 'count'],
  ['semantic-text', 'aliases'], ['no-visible-text', 'none'],
])
const stepKeys = new Set(['name', 'action', 'expect', 'target', 'value', 'capture'])
const locatorKeys = new Set(['testId', 'label', 'role', 'name', 'css', 'within'])
const chromiumArgs = ['--disable-background-networking', '--force-webrtc-ip-handling-policy=disable_non_proxied_udp']

function requireCondition(condition, message) {
  if (!condition) throw new ConfigurationError(message)
}

const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value)
const nonempty = value => typeof value === 'string' && value.trim().length > 0

function parseSizes(value) {
  const sizes = value.split(',').map(item => {
    const result = /^(\d{1,4})x(\d{1,4})$/.exec(item.trim())
    requireCondition(result && Number(result[1]) > 0 && Number(result[2]) > 0, 'Use positive WxH sizes.')
    return { width: Number(result[1]), height: Number(result[2]) }
  })
  requireCondition(sizes.length <= 8, 'Provide at most eight sizes.')
  requireCondition(new Set(sizes.map(({ width, height }) => `${width}x${height}`)).size === sizes.length,
    'Use distinct viewport sizes.')
  return sizes
}

function loopbackURL(value) {
  let url
  try {
    url = new URL(value)
  } catch {
    throw new ConfigurationError('Use a valid loopback HTTP(S) URL.')
  }
  const host = url.hostname
  const local = host === 'localhost' || host === '[::1]' || (net.isIPv4(host) && host.startsWith('127.'))
  requireCondition(local && ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password,
    'Use a loopback HTTP(S) URL without embedded credentials.')
  return url
}

function parse(args) {
  let parsed
  try {
    parsed = parseArgs({
      args, allowPositionals: true, options: {
        sizes: { type: 'string', default: DEFAULT_SIZES },
        timeout: { type: 'string', default: '3000' },
        'allow-origin': { type: 'string', multiple: true, default: [] },
        executable: { type: 'string' },
        'evidence-dir': { type: 'string' },
        help: { type: 'boolean', short: 'h' },
      },
    })
  } catch {
    throw new ConfigurationError('Invalid arguments. See --help.')
  }
  const { values, positionals } = parsed
  if (values.help) return { help: true }
  requireCondition(positionals.length === 2, 'Provide a journey JSON and a local target. See --help.')
  const [journey, input] = positionals
  const target = /\.html?$/i.test(input) && !input.includes('://') ? null : loopbackURL(input)
  const origins = values['allow-origin'].map(value => {
    const url = loopbackURL(value)
    requireCondition(url.href === `${url.origin}/`, 'Additional origins cannot include paths, queries or fragments.')
    return url.origin
  })
  requireCondition(target || !origins.length, 'Fixture runs are offline. Additional origins require a loopback server.')
  const timeout = Number(values.timeout)
  requireCondition(Number.isSafeInteger(timeout) && timeout >= 100 && timeout <= 30_000, 'Use --timeout from 100 to 30000.')
  return {
    journey, input, origins: new Set(target ? [target.origin, ...origins] : []),
    sizes: parseSizes(values.sizes), timeout, executablePath: values.executable,
    evidenceDir: values['evidence-dir'] && path.resolve(values['evidence-dir']),
  }
}

function validLocator(locator, scoped = true) {
  if (!isObject(locator) || Object.keys(locator).some(key => !locatorKeys.has(key))) return false
  if (Object.hasOwn(locator, 'within') && (!scoped || !validLocator(locator.within, false))) return false
  const keys = Object.keys(locator).filter(key => key !== 'within')
  if (Object.hasOwn(locator, 'role')) return keys.length === 2 && nonempty(locator.role) && nonempty(locator.name)
  return keys.length === 1 && keys[0] !== 'name' && nonempty(locator[keys[0]])
}

function validValue(kind, step) {
  const { value } = step
  if (kind === 'none') return !Object.hasOwn(step, 'value')
  if (kind === 'string') return typeof value === 'string'
  if (kind === 'nonempty') return nonempty(value)
  if (kind === 'geometry') return validTaskGeometry(value)
  if (kind === 'aliases') return nonempty(value) ||
    (Array.isArray(value) && value.length >= 1 && value.length <= 10 && value.every(nonempty))
  if (kind === 'count') return Number.isSafeInteger(value) && value >= 0
  return isObject(value) && Object.keys(value).length === 2 && nonempty(value.name) && typeof value.equals === 'string'
}

function validateJourney(journey) {
  requireCondition(isObject(journey) && Object.keys(journey).every(key => ['title', 'ready', 'steps'].includes(key)) &&
    nonempty(journey.title), 'Journey requires a title and steps.')
  if (Object.hasOwn(journey, 'ready')) {
    const { ready } = journey
    requireCondition(isObject(ready) && Object.keys(ready).length === 2 &&
      validLocator(ready.content) && validLocator(ready.action), 'Ready requires content and action locators.')
  }
  requireCondition(Array.isArray(journey.steps) && journey.steps.length >= 1 && journey.steps.length <= 150,
    'Journey requires between 1 and 150 steps.')
  const names = new Set()
  for (const [index, step] of journey.steps.entries()) {
    const prefix = `Step ${index + 1}`
    requireCondition(isObject(step) && Object.keys(step).every(key => stepKeys.has(key)) &&
      nonempty(step.name) && !names.has(step.name), `${prefix} requires a unique name and supported fields.`)
    names.add(step.name)
    const assertion = Object.hasOwn(step, 'expect')
    const action = Object.hasOwn(step, 'action')
    requireCondition(assertion !== action, `${prefix} requires one action or assertion.`)
    const operation = step.expect ?? step.action
    const kind = (assertion ? expectations : actions).get(operation)
    requireCondition(kind && validValue(kind, step), `${prefix} has an unknown operation or invalid value.`)
    if (operation === 'measure') {
      requireCondition(!Object.hasOwn(step, 'target'), `${prefix} must place its geometry selectors in value.`)
    } else {
      requireCondition(validLocator(step.target) || (operation === 'press' && !Object.hasOwn(step, 'target')),
        `${prefix} requires one valid locator. A page key press may omit it.`)
    }
    requireCondition(step.capture === undefined || typeof step.capture === 'boolean', `${prefix} capture must be boolean.`)
  }
  requireCondition(Object.hasOwn(journey.steps.at(-1), 'expect'), 'Journey must end with an assertion.')
}

function locate(page, target) {
  if (!target) return undefined
  if (target.testId) return page.getByTestId(target.testId)
  if (target.role) return page.getByRole(target.role, { name: target.name, exact: true })
  if (target.label) return page.getByLabel(target.label, { exact: true })
  return page.locator(target.css)
}

const normalize = value => value.replace(/\s+/g, ' ').trim()
const normalizeMeaning = value => normalize(value).toLowerCase()

// A text range can render even when its display:contents parent has no box.
function renderedText(elements) {
  const fragments = []
  for (const element of elements) {
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT)
    const range = document.createRange()
    while (walker.nextNode()) {
      const node = walker.currentNode
      if (!node.textContent.trim() || getComputedStyle(node.parentElement).visibility !== 'visible') continue
      let hidden = false
      for (let ancestor = node.parentElement; ancestor; ancestor = ancestor.parentElement) {
        const style = getComputedStyle(ancestor)
        if (style.display === 'none' || style.opacity === '0' || style.contentVisibility === 'hidden' ||
            (['absolute', 'fixed'].includes(style.position) &&
              /^rect\(0px, 0px, 0px, 0px\)$/.test(style.clip))) {
          hidden = true
          break
        }
      }
      if (hidden) continue
      range.selectNodeContents(node)
      if ([...range.getClientRects()].some(rect => rect.width > 0 && rect.height > 0)) {
        fragments.push(node.textContent)
      }
    }
  }
  return fragments.join(' ')
}

async function probe(locator, { expect, value }, timeout) {
  const count = await locator.count()
  if (expect === 'count') return count === value
  if (expect === 'no-visible-text') return normalize(await locator.evaluateAll(renderedText)) === ''
  if (expect === 'semantic-text') {
    if (count !== 1) return false
    const actual = normalizeMeaning(await locator.evaluateAll(renderedText))
    return [value].flat().some(alias => normalizeMeaning(alias) === actual)
  }
  if (count === 0) return expect === 'hidden'
  if (count > 1) return false
  const visible = await locator.isVisible()
  if (expect === 'hidden') return !visible
  if (!visible) return false
  const options = { timeout }
  switch (expect) {
    case 'visible': return true
    case 'in-viewport': return locator.evaluate(element => new Promise(resolve => {
      const observer = new IntersectionObserver(([entry]) => {
        observer.disconnect()
        resolve(entry.intersectionRatio >= 0.95 && element.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }))
      })
      observer.observe(element)
    }), undefined, options)
    case 'enabled': return locator.isEnabled(options)
    case 'disabled': return locator.isDisabled(options)
    case 'checked': return locator.isChecked(options)
    case 'unchecked': return !(await locator.isChecked(options))
    case 'focused': return locator.evaluate(element => element.getRootNode().activeElement === element, undefined, options)
    case 'text': return normalize(await locator.innerText(options)) === normalize(value)
    case 'value': return (await locator.inputValue(options)) === value
    case 'attribute': return (await locator.getAttribute(value.name, options)) === value.equals
  }
}

function scopedLocator(page, target) {
  const scope = target?.within && locate(page, target.within)
  return { scope, locator: locate(scope || page, target) }
}

async function waitForAssertion(page, step, timeout) {
  const { scope, locator } = scopedLocator(page, step.target)
  const deadline = Date.now() + timeout
  do {
    const remaining = Math.max(1, deadline - Date.now())
    if ((!scope || await scope.count() === 1) && await probe(locator, step, remaining)) return true
    if (Date.now() >= deadline) return false
    await delay(Math.min(50, deadline - Date.now()))
  } while (Date.now() < deadline)
  return false
}

async function runStep(page, step, timeout, checked) {
  if (step.expect) return waitForAssertion(page, step, timeout)
  if (step.action === 'measure') {
    checked.geometry = await page.evaluate(measureTaskGeometry, step.value)
    return true
  }
  const { scope, locator } = scopedLocator(page, step.target)
  if (scope) await scope.waitFor({ state: 'attached', timeout })
  const options = { timeout }
  switch (step.action) {
    case 'click': await locator.click(options); break
    case 'tap': await locator.tap(options); break
    case 'fill': await locator.fill(step.value, options); break
    case 'select': await locator.selectOption({ value: step.value }, options); break
    case 'check': await locator.check(options); break
    case 'uncheck': await locator.uncheck(options); break
    case 'press':
      if (locator) await locator.press(step.value, options)
      else await page.keyboard.press(step.value)
      break
  }
  return true
}

async function restrictContext(context, source, origins, diagnostics) {
  if (source.root) {
    await routeFixture(context, source, false)
  } else {
    await context.route('**/*', async route => {
      if (!origins.has(new URL(route.request().url()).origin)) {
        diagnostics.blockedRequests += 1
        return route.abort()
      }
      let response
      try {
        response = await route.fetch({ maxRedirects: 0, timeout: NAVIGATION_TIMEOUT })
        if (response.status() >= 300 && response.status() < 400 && response.headers().location) {
          diagnostics.blockedRequests += 1
          diagnostics.blockedRedirects += 1
          return await route.abort()
        }
        return await route.fulfill({ response })
      } catch {
        return route.abort().catch(() => {})
      } finally {
        if (response) await response.dispose().catch(() => {})
      }
    })
  }
  await context.routeWebSocket(/.*/, socket => {
    const origin = new URL(socket.url().replace(/^ws/, 'http')).origin
    if (origins.has(origin)) socket.connectToServer()
    else {
      diagnostics.blockedRequests += 1
      socket.close()
    }
  })
}

async function capture(page, result, options, index, stepIndex) {
  if (!options.evidenceDir) return
  const file = `viewport-${index + 1}-${stepIndex === undefined ? 'failure' : `step-${stepIndex + 1}`}.png`
  try {
    const buffer = await page.screenshot({ timeout: options.timeout })
    await fs.writeFile(path.join(options.evidenceDir, file), buffer, { mode: 0o600, flag: 'wx' })
    result.screenshot = file
  } catch {
    result.capture = 'unavailable'
  }
}

async function runJourney(browser, journey, source, options, index) {
  const viewport = options.sizes[index]
  const diagnostics = { pageErrors: 0, blockedRequests: 0, blockedRedirects: 0, blockedPopups: 0 }
  const result = { viewport, status: 'passed', diagnostics, steps: [] }
  const hasTouch = journey.steps.some(step => step.action === 'tap')
  const context = await browser.newContext({
    viewport, hasTouch, offline: Boolean(source.root), serviceWorkers: 'block', acceptDownloads: false,
  })
  try {
    await restrictContext(context, source, options.origins, diagnostics)
    const page = await context.newPage()
    page.setDefaultTimeout(options.timeout)
    page.on('pageerror', () => { diagnostics.pageErrors += 1 })
    context.on('page', popup => {
      diagnostics.blockedPopups += 1
      popup.close().catch(() => {})
    })
    try {
      const response = await page.goto(source.url, { waitUntil: 'domcontentloaded', timeout: NAVIGATION_TIMEOUT })
      if (response) result.httpStatus = response.status()
      if (!response?.ok()) throw new Error('Navigation error')
    } catch {
      result.status = 'failed'
      result.failure = 'initial-navigation'
      await capture(page, result, options, index)
      return result
    }
    if (journey.ready && !diagnostics.pageErrors) {
      const content = await waitForAssertion(page, { expect: 'visible', target: journey.ready.content }, options.timeout)
      const action = content && !diagnostics.pageErrors &&
        await waitForAssertion(page, { expect: 'enabled', target: journey.ready.action }, options.timeout)
      result.ready = { content, action: Boolean(action) }
    }
    if (diagnostics.pageErrors || (result.ready && !result.ready.action)) {
      result.status = 'failed'
      result.failure = diagnostics.pageErrors ? 'uncaught-page-error' : 'initial-task-not-ready'
      await capture(page, result, options, index)
      return result
    }
    for (const [stepIndex, step] of journey.steps.entries()) {
      const checked = { step: stepIndex + 1, name: step.name, operation: step.expect ?? step.action, status: 'passed' }
      result.steps.push(checked)
      try {
        if (!(await runStep(page, step, options.timeout, checked))) {
          checked.status = 'failed'
          checked.failure = 'assertion-unmet'
        }
      } catch (error) {
        checked.status = 'failed'
        checked.failure = error.name === 'TimeoutError' ? 'step-timeout' : 'step-error'
      }
      if (checked.status === 'failed') {
        result.status = 'failed'
        await capture(page, checked, options, index)
        break
      }
      if (step.capture) await capture(page, checked, options, index, stepIndex)
    }
    if (diagnostics.pageErrors || diagnostics.blockedPopups) {
      result.status = 'failed'
      result.failure = diagnostics.pageErrors ? 'uncaught-page-error' : 'blocked-popup'
      if (result.steps.every(step => step.status === 'passed')) await capture(page, result, options, index)
    }
    return result
  } finally {
    await context.close()
  }
}

async function main() {
  const options = parse(process.argv.slice(2))
  if (options.help) {
    process.stdout.write(help)
    return
  }
  let journey
  try {
    const source = await fs.readFile(options.journey)
    requireCondition(source.length <= 1_048_576, 'Journey JSON must be at most 1 MiB.')
    journey = JSON.parse(source.toString('utf8'))
  } catch (error) {
    if (error instanceof ConfigurationError) throw error
    throw new ConfigurationError('Could not read journey JSON.')
  }
  validateJourney(journey)
  const source = await resolveInput(options.input)
  const chromium = loadChromium()
  const browser = await chromium.launch({
    executablePath: options.executablePath, headless: true, chromiumSandbox: true,
    timeout: NAVIGATION_TIMEOUT, args: chromiumArgs,
  }).catch(() => { throw new ConfigurationError('Could not launch Chromium. Check the browser or use --executable.') })
  const runs = []
  try {
    if (options.evidenceDir) {
      await fs.mkdir(options.evidenceDir, { mode: 0o700 }).catch(() => {
        throw new ConfigurationError('The evidence directory must be new and its parent must exist.')
      })
    }
    for (const index of options.sizes.keys()) runs.push(await runJourney(browser, journey, source, options, index))
  } finally {
    await browser.close()
  }
  const status = runs.every(run => run.status === 'passed') ? 'passed' : 'failed'
  process.stdout.write(`${JSON.stringify({ title: journey.title, status, browser: browser.version(), runs }, null, 2)}\n`)
  process.exitCode = status === 'passed' ? 0 : 1
}

if (require.main === module) {
  main().catch(error => {
    process.stderr.write(`verify-web-journey: ${error instanceof ConfigurationError ? error.message : 'Could not prepare or run the journey.'}\n`)
    process.exitCode = 2
  })
}

module.exports = { loopbackURL, restrictContext, chromiumArgs }
