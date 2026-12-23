// Sample only the visible control bounds. Keep rendered pixels inside Node.
const { inflateSync } = require('node:zlib')
const { setTimeout: delay } = require('node:timers/promises')

const MAX_CONTROLS = 6
const VIDEO_SAMPLING_BUDGET = 3500
const SCREENSHOT_TIMEOUT = 600
const PIXEL_PNG_SIGNATURE = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])

function collectControls({ selector, limit, maxControls }) {
  const carouselSelector = '[aria-roledescription="carousel" i]'
  const targetSelector = '[aria-roledescription="slide" i], [role~="tabpanel"]'
  const clickable = 'button, [role~=button], [role~=tab], a[href]'
  const scopes = selector === undefined ? [document.body || document.documentElement] : document.querySelectorAll(selector)
  const samples = []
  const visited = new Set()
  let inspected = 0

  const path = element => {
    const parts = []
    for (let node = element; node.parentElement; node = node.parentElement) {
      let position = 1
      for (let sibling = node.previousElementSibling; sibling; sibling = sibling.previousElementSibling) position++
      parts.unshift(` > :nth-child(${position})`)
    }
    return ':root' + parts.join('')
  }
  const recognized = (element, carousel) => {
    const ids = (element.getAttribute('aria-controls') || '').trim().split(/\s+/).slice(0, 4)
    if (ids.some(id => {
      const target = id ? document.getElementById(id) : null
      return target === carousel || (target?.matches(targetSelector) && target.closest(carouselSelector) === carousel)
    })) return true
    const name = (element.getAttribute('aria-label') || element.textContent || '').trim()
    return /^(?:(?:previous|prev\.?|next)(?: slide| image| photo)?|(?:pause|play|start|stop)(?: slide show| slideshow| rotation| autoplay)?|(?:show |go to )?slide \d+(?: of \d+)?)$/i.test(name)
  }
  for (const scope of scopes) {
    const walker = document.createTreeWalker(scope, NodeFilter.SHOW_ELEMENT)
    for (let element = walker.currentNode; element; element = walker.nextNode()) {
      if (visited.has(element)) continue
      if (++inspected > limit || samples.length >= maxControls) return samples
      visited.add(element)
      if (!element.matches(clickable) || element.closest(':disabled,[aria-disabled=true],[aria-hidden=true],[inert]')) continue
      const carousel = element.closest(carouselSelector)
      if (!carousel || !recognized(element, carousel)) continue
      const css = getComputedStyle(element)
      if (css.display === 'none' || css.visibility !== 'visible') continue
      const box = element.getBoundingClientRect()
      if (box.width < 5 || box.height < 5 || box.right <= 0 || box.bottom <= 0 ||
          box.left >= innerWidth || box.top >= innerHeight) continue

      const controlPath = path(element)
      const hitPoints = [[0.5, 0.5], [0.25, 0.5], [0.75, 0.5]]
      if (box.width > 240 || box.height > 100 ||
          box.left < 0 || box.top < 0 || box.right > innerWidth || box.bottom > innerHeight ||
          hitPoints.some(([x, y]) => !element.contains(document.elementFromPoint(
            box.left + box.width * x, box.top + box.height * y)))) {
        samples.push({ selector: controlPath, reason: 'clip-or-occlusion' })
        continue
      }

      const icons = element.querySelectorAll('svg')
      const visibleText = []
      const textWalker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT)
      for (let node = textWalker.nextNode(), count = 0; node && count < 20; node = textWalker.nextNode(), count++) {
        if (!node.textContent.trim() || node.parentElement.closest('svg')) continue
        const range = document.createRange()
        range.selectNodeContents(node)
        const fragment = range.getBoundingClientRect()
        if (fragment.width < 3 || fragment.height < 3 ||
            fragment.left >= box.right || fragment.right <= box.left ||
            fragment.top >= box.bottom || fragment.bottom <= box.top) continue
        if (getComputedStyle(node.parentElement).visibility === 'visible') visibleText.push(node.parentElement)
      }

      let hideStyle
      let threshold
      if (icons.length === 1 && !visibleText.length) {
        hideStyle = `${controlPath} svg { opacity: 0 !important }`
        threshold = 3
      } else if (!icons.length && visibleText.length && visibleText.every(owner => owner === visibleText[0])) {
        const textCss = getComputedStyle(visibleText[0])
        // A background painted with currentColor can change when color is changed.
        // Suppress text ink only and preserve the element's computed color.
        hideStyle = `${path(visibleText[0])} { -webkit-text-fill-color: transparent !important; -webkit-text-stroke-color: transparent !important; text-shadow: none !important; text-decoration-color: transparent !important }`
        const fontSize = parseFloat(textCss.fontSize)
        threshold = fontSize >= 24 || (fontSize >= 18.667 && Number(textCss.fontWeight) >= 700) ? 3 : 4.5
      } else {
        samples.push({ selector: controlPath, reason: 'unsupported-control-ink' })
        continue
      }
      const x = Math.floor(box.left)
      const y = Math.floor(box.top)
      samples.push({
        selector: controlPath,
        hideStyle,
        threshold,
        clip: { x, y, width: Math.ceil(box.right) - x, height: Math.ceil(box.bottom) - y },
      })
    }
  }
  return samples
}

function paeth(left, up, upperLeft) {
  const estimate = left + up - upperLeft
  const dl = Math.abs(estimate - left)
  const du = Math.abs(estimate - up)
  const dc = Math.abs(estimate - upperLeft)
  if (dl <= du && dl <= dc) return left
  return du <= dc ? up : upperLeft
}

// Chromium screenshot PNGs are non-interlaced 8-bit RGB or RGBA.
function decodePng(buffer, width, height) {
  if (!buffer.subarray(0, 8).equals(PIXEL_PNG_SIGNATURE) || buffer.toString('ascii', 12, 16) !== 'IHDR' ||
      buffer.readUInt32BE(16) !== width || buffer.readUInt32BE(20) !== height ||
      buffer[24] !== 8 || buffer[26] !== 0 || buffer[27] !== 0 || buffer[28] !== 0) {
    throw new Error('Unsupported screenshot format')
  }
  const channels = buffer[25] === 2 ? 3 : buffer[25] === 6 ? 4 : 0
  if (!channels) throw new Error('Unsupported screenshot format')
  const chunks = []
  for (let offset = 8; offset + 12 <= buffer.length;) {
    const length = buffer.readUInt32BE(offset)
    const name = buffer.toString('ascii', offset + 4, offset + 8)
    if (offset + length + 12 > buffer.length) throw new Error('Invalid screenshot chunk')
    if (name === 'IDAT') chunks.push(buffer.subarray(offset + 8, offset + 8 + length))
    if (name === 'IEND') break
    offset += length + 12
  }
  const stride = width * channels
  const rawSize = height * (stride + 1)
  const raw = inflateSync(Buffer.concat(chunks), { maxOutputLength: rawSize })
  if (raw.length !== rawSize) throw new Error('Invalid screenshot dimensions')
  const pixels = Buffer.alloc(stride * height)
  for (let y = 0; y < height; y++) {
    const type = raw[y * (stride + 1)]
    if (type > 4) throw new Error('Invalid screenshot filter')
    for (let x = 0; x < stride; x++) {
      const index = y * stride + x
      const left = x < channels ? 0 : pixels[index - channels]
      const up = y === 0 ? 0 : pixels[index - stride]
      const upperLeft = x < channels || y === 0 ? 0 : pixels[index - stride - channels]
      const predictors = [0, left, up, (left + up) >> 1]
      const predictor = type === 4 ? paeth(left, up, upperLeft) : predictors[type]
      pixels[index] = raw[y * (stride + 1) + x + 1] + predictor
    }
  }
  return { pixels, channels }
}

const linearChannel = Array.from({ length: 256 }, (_, value) => {
  const channel = value / 255
  return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4
})
const luminance = (pixels, i) =>
  0.2126 * linearChannel[pixels[i]] + 0.7152 * linearChannel[pixels[i + 1]] + 0.0722 * linearChannel[pixels[i + 2]]

function inkContrast(original, background) {
  const { pixels: ink, channels } = original
  const surface = background.pixels
  if (ink.length !== surface.length || channels !== background.channels) return null
  const ratios = []
  for (let i = 0; i < ink.length; i += channels) {
    const difference = Math.max(...[0, 1, 2].map(channel => Math.abs(ink[i + channel] - surface[i + channel])))
    if (difference < 2 || (channels === 4 && (ink[i + 3] !== 255 || surface[i + 3] !== 255))) continue
    const a = luminance(ink, i)
    const b = luminance(surface, i)
    ratios.push((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05))
  }
  if (ratios.length < 6) return null
  // Use a strong sample so anti-aliased edge pixels do not dominate the measurement.
  ratios.sort((a, b) => a - b)
  return ratios[Math.floor((ratios.length - 1) * 0.95)]
}

async function measureCarouselContrast(page, probeOptions) {
  const controls = await page.evaluate(collectControls, { ...probeOptions, maxControls: MAX_CONTROLS })
  const signals = []
  for (const { selector, clip, hideStyle, threshold, reason } of controls) {
    const unverified = reason => signals.push({ selector, status: 'unverified', reason })
    if (reason) {
      unverified(reason)
      continue
    }
    try {
      const screenshotOptions = { clip, scale: 'css', timeout: SCREENSHOT_TIMEOUT }
      const first = await page.screenshot(screenshotOptions)
      const removed = await page.screenshot({ ...screenshotOptions, style: hideStyle })
      const last = await page.screenshot(screenshotOptions)
      if (!first.equals(last)) {
        unverified('unstable-screenshot')
        continue
      }
      const ratio = inkContrast(
        decodePng(first, clip.width, clip.height),
        decodePng(removed, clip.width, clip.height),
      )
      if (ratio === null) {
        unverified('insufficient-rendered-ink')
      } else if (ratio < threshold) {
        signals.push({ selector, status: 'low-contrast', ratio: Math.floor(ratio * 100) / 100, threshold })
      }
    } catch {
      unverified('screenshot-unavailable')
    }
  }
  return signals
}

// This function executes in the measured page and returns only geometry and style metadata.
function collectVideoText({ selector, limit }) {
  const path = function(element) {
  const parts = []
  for (let node = element; node.parentElement; node = node.parentElement) {
    let position = 1
    for (let sibling = node.previousElementSibling; sibling; sibling = sibling.previousElementSibling) position++
    parts.unshift(` > :nth-child(${position})`)
  }
  return ':root' + parts.join('')
}
  const videoNodes = [...document.querySelectorAll('video')].slice(0, 12)
  const videos = videoNodes.flatMap(video => {
    const rect = video.getBoundingClientRect()
    if (rect.width < 30 || rect.height < 30 || getComputedStyle(video).visibility !== 'visible' ||
        rect.left >= innerWidth || rect.right <= 0 || rect.top >= innerHeight || rect.bottom <= 0) return []
    return [{ video, rect }]
  })
  if (!videos.length) return []

  const scopes = selector === undefined ? [document.body || document.documentElement] : document.querySelectorAll(selector)
  const eligible = 'h1,h2,h3,h4,h5,h6,p,button,a[href],label,[role=button],[role=heading]'
  const visited = new Set()
  const candidates = []
  for (const scope of scopes) {
    const walker = document.createTreeWalker(scope, NodeFilter.SHOW_ELEMENT)
    for (let candidate = walker.currentNode; candidate; candidate = walker.nextNode()) {
      if (candidates.length >= 4 || visited.size >= limit) return candidates
      if (visited.has(candidate)) continue
      visited.add(candidate)
      if (!candidate.matches(eligible) || candidate.closest('[aria-hidden=true],[hidden],[inert]')) continue
      const box = candidate.getBoundingClientRect()
      const owners = videos.filter(({ video, rect }) => {
        if (!(video.compareDocumentPosition(candidate) & Node.DOCUMENT_POSITION_FOLLOWING)) return false
        let ancestor = candidate.parentElement
        for (let depth = 0; depth < 4 && ancestor && ancestor !== document.body; depth++, ancestor = ancestor.parentElement) {
          if (ancestor.contains(video)) {
            return box.width > 0 && box.height > 0 && box.left >= rect.left - 1 && box.right <= rect.right + 1 &&
              box.top >= rect.top - 1 && box.bottom <= rect.bottom + 1
          }
        }
        return false
      })
      if (owners.length !== 1) continue
      const { video } = owners[0]
      const candidatePath = path(candidate)
      const videoSelector = path(video)
      const gap = reason => candidates.push({ selector: candidatePath, videoSelector, reason })
      if (!video.currentSrc && !video.srcObject && video.readyState === 0 && !video.getAttribute('src') &&
          !video.querySelector('source')) continue
      const originalCss = getComputedStyle(candidate)
      if (originalCss.visibility !== 'visible') continue
      if (video.paused || video.ended || video.readyState < 2) {
        gap('video-not-playing')
        continue
      }

      // A single text owner lets the screenshot styles mask the glyphs without changing layout.
      const textNodes = []
      const textWalker = document.createTreeWalker(candidate, NodeFilter.SHOW_TEXT)
      for (let node = textWalker.nextNode(), count = 0; node && count < 24; node = textWalker.nextNode(), count++) {
        if (node.textContent.trim() && !node.parentElement.closest('svg')) textNodes.push(node)
      }
      const owner = textNodes[0]?.parentElement
      if (!owner || owner.childElementCount || textNodes.some(node => node.parentElement !== owner)) {
        gap('unsupported-video-overlay-ink')
        continue
      }
      const range = document.createRange()
      range.selectNodeContents(owner)
      const rect = range.getBoundingClientRect()
      const ownerRect = owner.getBoundingClientRect()
      const clip = {
        x: Math.floor(rect.left), y: Math.floor(rect.top),
        width: Math.ceil(rect.right) - Math.floor(rect.left), height: Math.ceil(rect.bottom) - Math.floor(rect.top),
      }
      const covered = [[0.25, 0.5], [0.5, 0.5], [0.75, 0.5]].some(([x, y]) =>
        !candidate.contains(document.elementFromPoint(rect.left + rect.width * x, rect.top + rect.height * y)))
      if (rect.left < 0 || rect.top < 0 || rect.right > innerWidth || rect.bottom > innerHeight ||
          clip.width > 480 || clip.height > 130 || clip.width < 4 || clip.height < 4 || covered ||
          rect.left < ownerRect.left - 1 || rect.right > ownerRect.right + 1 ||
          rect.top < ownerRect.top - 1 || rect.bottom > ownerRect.bottom + 1) {
        gap('clip-or-occlusion')
        continue
      }
      const css = getComputedStyle(owner)
      const ink = (css.webkitTextFillColor || css.color).match(/^rgb\((\d+), (\d+), (\d+)\)$/)
      let unsupported = false
      for (let node = owner; node; node = node.parentElement) {
        const style = getComputedStyle(node)
        if (style.opacity !== '1' || style.transform !== 'none' || style.mixBlendMode !== 'normal' ||
            style.filter !== 'none' || style.rotate !== 'none' || style.scale !== 'none' ||
            style.translate !== 'none' || style.maskImage !== 'none' || style.clipPath !== 'none') {
          unsupported = true
          break
        }
      }
      if (!ink || unsupported || css.textShadow !== 'none' || parseFloat(css.webkitTextStrokeWidth) > 0 ||
          css.backgroundClip === 'text' || ['::before', '::after'].some(pseudo =>
            !['none', 'normal'].includes(getComputedStyle(owner, pseudo).content))) {
        gap('unsupported-video-overlay-ink')
        continue
      }
      const fontSize = parseFloat(css.fontSize)
      const threshold = fontSize >= 24 || (fontSize >= 18.667 && Number(css.fontWeight) >= 700) ? 3 : 4.5
      candidates.push({
        selector: candidatePath, videoSelector, ownerSelector: path(owner), clip, threshold,
        ink: ink.slice(1).map(Number), inkStyle: css.webkitTextFillColor || css.color,
      })
    }
  }
  return candidates
}

function readVideoState({ selector, videoSelector, ownerSelector, inkStyle }) {
  const video = document.querySelector(videoSelector)
  const owner = document.querySelector(ownerSelector)
  const overlay = document.querySelector(selector)
  if (!video || !owner || !overlay?.contains(owner) || video.paused || video.ended || video.readyState < 2) return null
  const css = getComputedStyle(owner)
  if ((css.webkitTextFillColor || css.color) !== inkStyle) return null
  const range = document.createRange()
  range.selectNodeContents(owner)
  const rect = range.getBoundingClientRect()
  const movie = video.getBoundingClientRect()
  if (rect.left < movie.left || rect.right > movie.right || rect.top < movie.top || rect.bottom > movie.bottom ||
      [0.25, 0.5, 0.75].some(x => !overlay.contains(document.elementFromPoint(
        rect.left + rect.width * x, rect.top + rect.height / 2)))) return null
  const x = Math.floor(rect.left)
  const y = Math.floor(rect.top)
  return {
    time: video.currentTime,
    frames: video.getVideoPlaybackQuality().totalVideoFrames,
    clip: { x, y, width: Math.ceil(rect.right) - x, height: Math.ceil(rect.bottom) - y },
  }
}

function maskedContrast(backdrop, glyphPositions, foreground) {
  const ratios = glyphPositions.map(position => {
    const background = luminance(backdrop.pixels, position * backdrop.channels)
    return (Math.max(background, foreground) + 0.05) / (Math.min(background, foreground) + 0.05)
  }).sort((first, second) => first - second)
  // The lower tenth percentile allows isolated pixels to differ without dominating the result.
  return ratios[Math.floor(ratios.length * 0.1)]
}

async function measureVideoContrast(page, probeOptions) {
  const deadline = Date.now() + VIDEO_SAMPLING_BUDGET
  const candidates = await page.evaluate(collectVideoText, probeOptions)
  const signals = []
  for (const candidate of candidates) {
    const { selector, videoSelector, ownerSelector, clip, ink, threshold, reason } = candidate
    const evidence = { selector, videoSelector }
    const unverified = reason => signals.push({ ...evidence, status: 'unverified', reason })
    if (reason) {
      unverified(reason)
      continue
    }
    try {
      if (Date.now() >= deadline) {
        unverified('video-sampling-budget-exhausted')
        continue
      }
      const options = { clip, scale: 'css', timeout: SCREENSHOT_TIMEOUT }
      const textOnly = '-webkit-text-stroke-color: transparent !important; text-decoration-color: transparent !important;'
      const mask = await page.screenshot({ ...options, style: `${ownerSelector} {
        -webkit-text-fill-color: white !important; background: black !important; ${textOnly}
      }` })
      const bitmap = decodePng(mask, clip.width, clip.height)
      const glyphPositions = []
      let black = 0
      for (let offset = 0; offset < bitmap.pixels.length; offset += bitmap.channels) {
        if (bitmap.pixels.subarray(offset, offset + 3).every(value => value >= 235)) {
          glyphPositions.push(offset / bitmap.channels)
        } else if (bitmap.pixels.subarray(offset, offset + 3).every(value => value <= 20)) {
          black++
        }
      }
      if (glyphPositions.length < 6 || black < clip.width * clip.height / 3) {
        unverified('insufficient-rendered-video-overlay-ink')
        continue
      }

      const foreground = luminance(ink, 0)
      const samples = []
      const withinClip = state => state && Object.keys(clip).every(key => state.clip[key] === clip[key])
      let lastFrame = -1
      let lastTime = -Infinity
      for (let attempt = 0; attempt < 4 && samples.length < 3 && Date.now() < deadline; attempt++) {
        if (attempt) await delay(100)
        const before = await page.evaluate(readVideoState, candidate)
        if (!withinClip(before)) break
        if (before.frames <= lastFrame || before.time <= lastTime) continue
        const hidden = await page.screenshot({ ...options, style: `${ownerSelector} {
          -webkit-text-fill-color: transparent !important; ${textOnly}
        }` })
        const after = await page.evaluate(readVideoState, candidate)
        if (!withinClip(after) || after.time < before.time) break
        lastFrame = after.frames
        lastTime = after.time
        const backdrop = decodePng(hidden, clip.width, clip.height)
        const ratio = maskedContrast(backdrop, glyphPositions, foreground)
        samples.push({ time: Math.round(before.time * 100) / 100, ratio: Math.floor(ratio * 100) / 100 })
      }
      if (samples.some(sample => sample.ratio < threshold)) {
        signals.push({ ...evidence, status: 'low-contrast', threshold, samples })
      } else if (samples.length < 3) {
        signals.push({ ...evidence, status: 'unverified', reason: 'insufficient-advancing-video-samples', threshold, samples })
      }
    } catch {
      unverified('screenshot-unavailable')
    }
  }
  return signals
}

module.exports = { measureCarouselContrast, measureVideoContrast }
