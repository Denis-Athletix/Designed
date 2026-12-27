#!/usr/bin/env node

const fs = require('node:fs/promises')
const path = require('node:path')
const { createInterface } = require('node:readline')
const { parseArgs } = require('node:util')
const { performance } = require('node:perf_hooks')
const { loadChromium, resolveInput } = require('./measure-web.cjs')
const { loopbackURL, restrictContext, chromiumArgs } = require('./verify-web-journey.cjs')

const help = `Usage: node run-persona-journey.cjs --evidence-dir <new-directory> [--executable <path>] <plan.json> <local fixture or loopback URL>

Run one interactive persona journey with disposable data in a fresh browser.
Read commands from stdin as JSON lines and write JSON events to stdout.
See references/persona-journeys.md for the plan, commands and report.
Exit 0 records the reviewer's outcome. Exit 1 records an interrupted run.
Exit 2 indicates setup failure.
`

const allowedFields = {
  inspect: ['capture'], press: ['key'], type: ['text'], click: ['target'], tap: ['target'],
  fill: ['target', 'text'], choose: ['target', 'label'], scroll: ['deltaY', 'point'], back: [], reload: [],
  finish: ['outcome', 'summary', 'friction'],
}
const inputActions = {
  keyboard: ['press', 'type'],
  touch: ['tap', 'fill', 'choose', 'scroll'],
  pointer: ['click', 'fill', 'choose', 'scroll'],
}
const keyboardKey = /^(Tab|Shift\+Tab|Enter|Escape|Space|Arrow(Up|Down|Left|Right)|Backspace|Delete|Home|End|Page(Up|Down)|(Control|Meta)\+A)$/
const text = (value, limit) => typeof value === 'string' && value.trim().length > 0 && value.length <= limit
const integer = (value, min, max) => Number.isSafeInteger(value) && value >= min && value <= max
const exactFields = (object, fields) => object && typeof object === 'object' && !Array.isArray(object) &&
  Object.keys(object).length === fields.length && fields.every(field => Object.hasOwn(object, field))

function validatePlan(plan) {
  if (!exactFields(plan, ['persona', 'goal', 'successCue', 'viewport', 'input', 'maxActions', 'timeoutMs']) ||
      !text(plan.persona, 500) || !text(plan.goal, 1500) || !text(plan.successCue, 1500) ||
      !exactFields(plan.viewport, ['width', 'height']) ||
      !integer(plan.viewport.width, 200, 3840) || !integer(plan.viewport.height, 200, 2160) ||
      !Object.hasOwn(inputActions, plan.input) || !integer(plan.maxActions, 1, 100) ||
      !integer(plan.timeoutMs, 1000, 900000)) {
    throw new Error('Invalid persona plan. See references/persona-journeys.md.')
  }
}

function emit(event) {
  process.stdout.write(JSON.stringify(event) + '\n')
}

function visiblePoint(element, rectangle = element.getBoundingClientRect()) {
  if (!element.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return null
  const left = Math.max(0, rectangle.left)
  const right = Math.min(innerWidth, rectangle.right)
  const top = Math.max(0, rectangle.top)
  const bottom = Math.min(innerHeight, rectangle.bottom)
  if (left >= right || top >= bottom) return null
  for (const vertical of [0.5, 0.1, 0.9]) {
    for (const horizontal of [0.5, 0.1, 0.9]) {
      const x = left + (right - left) * horizontal
      const y = top + (bottom - top) * vertical
      if (element.contains(document.elementFromPoint(x, y))) return { x, y }
    }
  }
  return null
}

async function locateTarget(page, target, allowPoint) {
  if (allowPoint && validPoint(page, target)) return { point: target }
  if (!exactFields(target, ['role', 'name']) || !text(target.role, 50) || !text(target.name, 300)) {
    throw new Error('Use a named accessible target or a point within the current viewport.')
  }
  const locator = page.getByRole(target.role, { name: target.name, exact: true })
  if (await locator.count() !== 1) throw new Error('The named target is absent or ambiguous.')
  const point = await locator.evaluate(visiblePoint)
  if (!point) throw new Error('The named target is clipped or outside the viewport. Explore the page first.')
  return { locator, point }
}

function validPoint(page, point) {
  const { width, height } = page.viewportSize()
  return exactFields(point, ['x', 'y']) && integer(point.x, 0, width - 1) && integer(point.y, 0, height - 1)
}

function scrollAtPoint({ deltaY, point }) {
  if (point) {
    for (let element = document.elementFromPoint(point.x, point.y); element; element = element.parentElement) {
      const overflow = getComputedStyle(element).overflowY
      if (!['auto', 'scroll'].includes(overflow) || element.scrollHeight <= element.clientHeight) continue
      const canScroll = deltaY > 0
        ? element.scrollTop < element.scrollHeight - element.clientHeight - 0.5
        : element.scrollTop > 0
      if (!canScroll) continue
      element.scrollBy({ top: deltaY, behavior: 'instant' })
      return
    }
  }
  window.scrollBy({ top: deltaY, behavior: 'instant' })
}

async function runAction(page, plan, command, timeout) {
  const { op, target, key, deltaY } = command
  if (op === 'back' || op === 'reload') {
    const navigate = op === 'back' ? page.goBack.bind(page) : page.reload.bind(page)
    await navigate({ timeout, waitUntil: 'domcontentloaded' })
    return
  }
  if (!inputActions[plan.input].includes(op)) throw new Error('This operation does not match the persona input mode.')
  if (op === 'press') {
    if (typeof key !== 'string' || !keyboardKey.test(key)) throw new Error('Unsupported exploration key.')
    await page.keyboard.press(key)
    return
  }
  if (op === 'scroll') {
    if (!integer(deltaY, -page.viewportSize().height, page.viewportSize().height) || deltaY === 0) {
      throw new Error('Scroll by at most one viewport per action.')
    }
    if (command.point && !validPoint(page, command.point)) throw new Error('Use a scroll point within the viewport.')
    await page.evaluate(scrollAtPoint, { deltaY, point: command.point })
    return
  }
  if ((op === 'type' || op === 'fill') && (typeof command.text !== 'string' || command.text.length > 2000)) {
    throw new Error('Use a disposable text value of up to 2000 characters.')
  }
  if (op === 'type') {
    const focused = page.locator(':focus')
    if (await focused.count() !== 1 || !await focused.isEditable({ timeout })) {
      throw new Error('Focus an editable field first.')
    }
    await page.keyboard.insertText(command.text)
    return
  }
  const { locator, point } = await locateTarget(page, target, op === 'click' || op === 'tap')
  if (op === 'fill') {
    await locator.fill(command.text, { timeout })
  } else if (op === 'choose') {
    if (!text(command.label, 300)) throw new Error('Use the exact visible option label.')
    await locator.selectOption({ label: command.label }, { timeout })
  } else if (op === 'tap') {
    await page.touchscreen.tap(point.x, point.y)
  } else {
    await page.mouse.click(point.x, point.y)
  }
}

function viewportObservation(hitPoint) {
  const clean = value => (value || '').replace(/\s+/g, ' ').trim().slice(0, 300)
  const name = node => clean(Array.from((node.getAttribute('aria-labelledby') || '').split(/\s+/),
    id => document.getElementById(id)?.innerText || '').join(' ')) || clean(node.getAttribute('aria-label')) ||
    clean(Array.from(node.labels || [], label => label.innerText).join(' ')) || clean(node.innerText) ||
    clean(node.getAttribute('title')) || clean(node.getAttribute('placeholder'))
  const controlSelector = 'a[href], button, input:not([type=hidden]), select, textarea, summary, [tabindex], [role=button], [role=link], [role=checkbox], [role=radio], [role=switch], [role=tab]'
  const controls = []
  const candidates = document.querySelectorAll(controlSelector)
  let inspected = 0
  for (const node of candidates) {
    if (++inspected > 2000 || controls.length >= 100) break
    const point = hitPoint(node)
    if (!point) continue
    controls.push({
      tag: node.tagName.toLowerCase(),
      role: node.getAttribute('role'),
      name: name(node),
      point: { x: Math.round(point.x), y: Math.round(point.y) },
      disabled: node.matches(':disabled, [aria-disabled=true]'),
      current: node.getAttribute('aria-current') || node.getAttribute('aria-selected'),
    })
  }
  const visibleText = []
  const range = document.createRange()
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  let inspectedText = 0
  let textLength = 0
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (++inspectedText > 4000 || textLength >= 12000) break
    const value = clean(node.textContent)
    if (!value || node.parentElement.closest('script, style, template, select')) continue
    range.selectNodeContents(node)
    if (!Array.from(range.getClientRects()).some(rect => hitPoint(node.parentElement, rect))) continue
    visibleText.push(value)
    textLength += value.length
  }
  const active = document.activeElement
  const focused = active && active !== document.body && hitPoint(active) ? {
    tag: active.tagName.toLowerCase(), name: name(active),
  } : null
  return {
    scrollX: window.scrollX,
    scrollY: window.scrollY,
    focused, controls, visibleText,
    truncated: inspected > 2000 || controls.length >= 100 || inspectedText > 4000 || textLength >= 12000,
  }
}

async function inspect(page, command, report, directory, timeout) {
  // Pass only the fixed measurement functions. The page receives no persona input.
  const position = await page.evaluate(`(${viewportObservation})(${visiblePoint})`)
  const entry = {
    number: report.observations.length + 1,
    afterAction: report.actions.length,
    ...position,
  }
  if (command.capture) {
    entry.screenshot = `observation-${entry.number}.png`
    await page.screenshot({ path: path.join(directory, entry.screenshot), timeout })
  }
  report.observations.push(entry)
  emit({ event: 'observation', ...entry })
}

function finish(command, report) {
  if (!['reached', 'partial', 'blocked'].includes(command.outcome) || !text(command.summary, 1500) ||
      !Array.isArray(command.friction) || command.friction.length > 30 ||
      !command.friction.every(item => exactFields(item, ['observation', 'note']) &&
        integer(item.observation, 1, report.observations.length) && text(item.note, 750))) {
    throw new Error('Finish with an outcome, a summary, and friction linked to recorded observations.')
  }
  if (report.observations.at(-1)?.afterAction !== report.actions.length) {
    throw new Error('Inspect the interface after the final action before finishing.')
  }
  report.outcome = command.outcome
  report.summary = command.summary
  report.friction = command.friction
  report.termination = 'reported'
}

function readWithin(iterator, milliseconds) {
  let timer
  const timeout = new Promise(resolve => { timer = setTimeout(() => resolve({ expired: true }), milliseconds) })
  return Promise.race([iterator.next(), timeout]).finally(() => clearTimeout(timer))
}

async function walk(page, plan, directory, report) {
  const input = createInterface({ input: process.stdin, terminal: false, crlfDelay: Infinity })
  const iterator = input[Symbol.asyncIterator]()
  const deadline = performance.now() + plan.timeoutMs
  try {
    while (!report.termination) {
      const remaining = Math.ceil(deadline - performance.now())
      if (remaining <= 0) break
      const next = await readWithin(iterator, remaining)
      if (next.expired) break
      if (next.done) {
        report.termination = 'input-ended'
        return
      }
      const timeout = Math.min(3000, Math.max(1, Math.ceil(deadline - performance.now())))
      try {
        const command = next.value.length <= 8192 ? JSON.parse(next.value) : null
        const op = command?.op
        if (typeof op !== 'string' || !Object.hasOwn(allowedFields, op) ||
            Object.keys(command).some(field => field !== 'op' && !allowedFields[op].includes(field))) {
          throw new Error('Invalid persona command.')
        }
        if (op === 'inspect') {
          if (report.observations.length >= plan.maxActions + 6) throw new Error('Observation limit reached.')
          if (command.capture !== undefined && typeof command.capture !== 'boolean') throw new Error('Use a boolean capture flag.')
          await inspect(page, command, report, directory, timeout)
        } else if (op === 'finish') {
          finish(command, report)
        } else {
          if (!report.observations.length) throw new Error('Inspect the starting interface before acting.')
          if (report.actions.length >= plan.maxActions) throw new Error('Action budget reached. Inspect and report the outcome.')
          const record = { number: report.actions.length + 1, op }
          if (op === 'press' && typeof command.key === 'string' && keyboardKey.test(command.key)) record.key = command.key
          try {
            await runAction(page, plan, command, timeout)
            record.status = 'applied'
          } catch (error) {
            record.status = 'failed'
            record.reason = error.name === 'TimeoutError' ? 'action-timeout' : 'action-unavailable'
          }
          report.actions.push(record)
          emit({ event: 'action', ...record })
        }
      } catch (error) {
        emit({ event: 'error', reason: error.name === 'SyntaxError' ? 'Invalid JSON.' : error.message.split('\n')[0].slice(0, 180) })
      }
    }
    if (!report.termination) report.termination = 'time-limit'
  } finally {
    input.close()
    process.stdin.pause()
  }
}

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: { 'evidence-dir': { type: 'string' }, executable: { type: 'string' }, help: { type: 'boolean', short: 'h' } },
  })
  if (values.help) return process.stdout.write(help)
  if (positionals.length !== 2 || !values['evidence-dir']) throw new Error('Provide a plan, test target and new evidence directory.')
  const [planFile, target] = positionals
  const data = await fs.readFile(planFile)
  if (data.length > 32000) throw new Error('Persona plan must be at most 32 KB.')
  const plan = JSON.parse(data.toString('utf8'))
  validatePlan(plan)
  const origin = /\.html?$/i.test(target) && !target.includes('://') ? null : loopbackURL(target).origin
  const source = await resolveInput(target)
  const directory = path.resolve(values['evidence-dir'])
  await fs.mkdir(directory, { mode: 0o700 })
  const chromium = loadChromium()
  const browser = await chromium.launch({ headless: true, executablePath: values.executable,
    chromiumSandbox: true, args: chromiumArgs, timeout: 15000 })
  const report = { plan, browser: browser.version(), actions: [], observations: [],
    diagnostics: { pageErrors: 0, blockedRequests: 0, blockedRedirects: 0, blockedPopups: 0 } }
  const start = performance.now()
  try {
    const context = await browser.newContext({
      viewport: plan.viewport, hasTouch: plan.input === 'touch',
      offline: Boolean(source.root), serviceWorkers: 'block', acceptDownloads: false,
    })
    await restrictContext(context, source, new Set(origin ? [origin] : []), report.diagnostics)
    const page = await context.newPage()
    page.setDefaultTimeout(3000)
    page.on('pageerror', () => { report.diagnostics.pageErrors++ })
    page.on('dialog', dialog => { dialog.dismiss().catch(() => {}) })
    context.on('page', popup => {
      report.diagnostics.blockedPopups++
      popup.close().catch(() => {})
    })
    const response = await page.goto(source.url, { waitUntil: 'domcontentloaded', timeout: Math.min(15000, plan.timeoutMs) })
    if (!response?.ok()) throw new Error('Initial page unavailable.')
    emit({ event: 'ready', plan })
    await walk(page, plan, directory, report)
  } catch {
    report.termination = 'browser-unavailable'
  } finally {
    report.elapsedMs = Math.round(performance.now() - start)
    await browser.close()
  }
  const keys = report.actions.filter(record => record.op === 'press')
  report.counts = {
    actions: report.actions.length,
    failedActions: report.actions.filter(record => record.status === 'failed').length,
    tabs: keys.filter(record => ['Tab', 'Shift+Tab'].includes(record.key) && record.status === 'applied').length,
    scrolls: report.actions.filter(record => record.op === 'scroll' && record.status === 'applied').length,
  }
  await fs.writeFile(path.join(directory, 'report.json'), JSON.stringify(report, null, 2) + '\n', { mode: 0o600, flag: 'wx' })
  emit({ event: 'report', termination: report.termination, outcome: report.outcome ?? null, counts: report.counts })
  process.exitCode = report.termination === 'reported' ? 0 : 1
}

main().catch(() => {
  process.stderr.write('run-persona-journey: Could not start the local journey. Check plan, browser and evidence directory.\n')
  process.exitCode = 2
})
