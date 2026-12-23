(options = {}) => {
  // Snapshot this document's light DOM in CSS pixels. Range and box geometry
  // supply review hints, without sampling pixels or testing pointer activation.
  const { selector, minTarget = 24, limit = 500, primarySelector, primaryOnly = false } = options;
  if (!Number.isInteger(limit) || limit < 1) throw new Error("limit must be a positive integer");
  if (!Number.isFinite(minTarget) || minTarget < 0) throw new Error("minTarget must be nonnegative");

  const root = document.documentElement;
  const scrollRoot = document.scrollingElement || root;
  const tolerance = 0.5;
  const round = value => Math.round(value * 100) / 100;
  const bounds = rect => {
    const { x, y, width, height } = rect;
    return { x: round(x), y: round(y), width: round(width), height: round(height) };
  };
  const styles = new WeakMap();
  const style = element => {
    if (!styles.has(element)) styles.set(element, getComputedStyle(element));
    return styles.get(element);
  };
  const closedSummaries = new WeakMap();
  const hiddenByDisclosure = node => {
    for (let ancestor = node.parentElement; ancestor; ancestor = ancestor.parentElement) {
      if (!(ancestor instanceof HTMLDetailsElement) || ancestor.open) continue;
      if (!closedSummaries.has(ancestor)) closedSummaries.set(ancestor, ancestor.querySelector(":scope > summary"));
      if (!closedSummaries.get(ancestor)?.contains(node)) return true;
    }
    return false;
  };
  const viewportGeometry = () => ({
    width: innerWidth,
    height: innerHeight,
    documentWidth: scrollRoot.scrollWidth,
    documentHeight: scrollRoot.scrollHeight,
    scrollX: window.scrollX,
    scrollY: window.scrollY,
    devicePixelRatio
  });
  const unverified = reason => ({ status: "unverified", reason });
  const primaryAction = () => {
    let candidates;
    try {
      candidates = document.querySelectorAll(primarySelector);
    } catch {
      return unverified("invalid-selector");
    }
    let match;
    for (const element of candidates) {
      if (hiddenByDisclosure(element)) continue;
      if (element.checkVisibility && !element.checkVisibility({
        checkOpacity: true, checkVisibilityCSS: true, contentVisibilityAuto: true
      })) continue;
      const rect = element.getBoundingClientRect();
      if (style(element).visibility !== "visible" || !rect.width || !rect.height) continue;
      let left = Math.max(rect.left, 0);
      let top = Math.max(rect.top, 0);
      let right = Math.min(rect.right, innerWidth);
      let bottom = Math.min(rect.bottom, innerHeight);
      for (let node = element; node && left < right && top < bottom; node = node.parentElement) {
        const css = style(node);
        if (Number(css.opacity) === 0 || (node !== element && css.contentVisibility === "hidden")) {
          right = left;
          break;
        }
        if (node === element || node === scrollRoot || css.display === "contents" || css.display === "inline") continue;
        const box = node.getBoundingClientRect();
        if (css.overflowX !== "visible") {
          left = Math.max(left, box.left + node.clientLeft);
          right = Math.min(right, box.left + node.clientLeft + node.clientWidth);
        }
        if (css.overflowY !== "visible") {
          top = Math.max(top, box.top + node.clientTop);
          bottom = Math.min(bottom, box.top + node.clientTop + node.clientHeight);
        }
      }
      if (left >= right || top >= bottom) continue;
      if (match) return unverified("ambiguous");
      match = bounds(rect);
    }
    return match ? { status: "measured", rect: match } : unverified("missing");
  };
  const primary = primarySelector === undefined ? {} : { primaryAction: primaryAction() };
  if (primaryOnly) return { viewport: viewportGeometry(), ...primary };

  let scopes;
  try {
    scopes = selector === undefined ? [document.body || root] : document.querySelectorAll(selector);
  } catch {
    throw new Error("Invalid scope selector");
  }
  if (!scopes.length) throw new Error("Scope selector matched no elements");

  const paths = new WeakMap([[root, ":root"]]);
  // Positions provide a usable selector without copying custom tags, IDs, or classes.
  const path = element => {
    const parts = [];
    let node = element;
    while (!paths.has(node)) {
      let index = 1;
      for (let sibling = node.previousElementSibling; sibling; sibling = sibling.previousElementSibling) index++;
      parts.push([node, index]);
      node = node.parentElement;
    }
    let result = paths.get(node);
    while (parts.length) {
      const [child, index] = parts.pop();
      result += " > :nth-child(" + index + ")";
      paths.set(child, result);
    }
    return result;
  };
  const clipAxes = value => value === "hidden" || value === "clip";
  const whitespace = /^\s*$/u;
  const blockEffects = css =>
    Number(css.opacity) !== 1 || css.mixBlendMode !== "normal" ||
    css.filter !== "none" || (css.backdropFilter && css.backdropFilter !== "none") ||
    (css.maskImage && css.maskImage !== "none") || css.clipPath !== "none";
  const color = value => {
    const match = /^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)$/.exec(value);
    return match ? [Number(match[1]), Number(match[2]), Number(match[3]), Number(match[4] ?? 1)] : null;
  };
  const luminance = rgb => rgb.slice(0, 3).reduce((sum, component, index) => {
    const value = component / 255;
    const linear = value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
    return sum + linear * [0.2126, 0.7152, 0.0722][index];
  }, 0);
  const unknown = reason => ({ ratio: null, reason });
  const generated = new WeakMap();
  const hasGeneratedContent = element => {
    if (!generated.has(element)) {
      const painted = ["::before", "::after"].some(pseudo => {
        const css = getComputedStyle(element, pseudo);
        return css.display !== "none" && css.content !== "none" && css.content !== "normal";
      });
      generated.set(element, painted);
    }
    return generated.get(element);
  };
  const cornerProperties = ["borderTopLeftRadius", "borderTopRightRadius", "borderBottomRightRadius", "borderBottomLeftRadius"];
  const transformed = css => ["transform", "rotate", "scale", "translate", "perspective"].some(property =>
    css[property] && css[property] !== "none") || (css.zoom && Number(css.zoom) !== 1);
  const radiusTolerance = 2;
  const circularRadii = (css, rect) => {
    const maximum = Math.min(rect.width, rect.height) / 2;
    const values = cornerProperties.map(property => /^([\d.]+)px$/.exec(css[property]));
    if (values.some(value => !value || Number(value[1]) >= maximum - tolerance)) return null;
    return values.map(value => Number(value[1]));
  };
  const surfacePaint = css => {
    if (css.backgroundImage !== "none" || css.backgroundClip !== "border-box" ||
        css.clipPath !== "none" || (css.maskImage && css.maskImage !== "none")) return null;
    const background = color(css.backgroundColor);
    const border = ["Top", "Right", "Bottom", "Left"].every(side =>
      parseFloat(css["border" + side + "Width"]) > 0 && color(css["border" + side + "Color"])?.[3] > 0);
    return background?.[3] === 1 || border ? { background: css.backgroundColor, border } : null;
  };
  const nestedRadii = [];
  const inspectNestedRadii = (inner, rect, ancestors) => {
    const outer = inner.parentElement;
    if (!outer || outer === document.body || outer === root) return;
    const innerStyle = style(inner);
    const outerStyle = style(outer);
    const innerPaint = surfacePaint(innerStyle);
    const outerPaint = surfacePaint(outerStyle);
    if (!innerPaint || !outerPaint ||
        (innerPaint.background === outerPaint.background && !innerPaint.border && !outerPaint.border) ||
        ancestors.some(node => transformed(style(node))) ||
        inner.getClientRects().length !== 1 || outer.getClientRects().length !== 1) return;
    const outerRect = outer.getBoundingClientRect();
    const outerRadii = circularRadii(outerStyle, outerRect);
    const innerRadii = circularRadii(innerStyle, rect);
    if (!outerRadii || !innerRadii) return;
    const inset = {
      top: rect.top - outerRect.top,
      right: outerRect.right - rect.right,
      bottom: outerRect.bottom - rect.bottom,
      left: rect.left - outerRect.left
    };
    const edges = Object.values(inset);
    if (Math.min(...edges) <= tolerance) return;
    const corners = [];
    const pairs = [[inset.left, inset.top], [inset.right, inset.top],
      [inset.right, inset.bottom], [inset.left, inset.bottom]];
    const names = ["top-left", "top-right", "bottom-right", "bottom-left"];
    for (let index = 0; index < names.length; index++) {
      const [x, y] = pairs[index];
      const outerRadius = outerRadii[index];
      const innerRadius = innerRadii[index];
      if (Math.abs(x - y) > tolerance || outerRadius <= Math.max(x, y)) continue;
      const expectedRadius = outerRadius - (x + y) / 2;
      const delta = innerRadius - expectedRadius;
      if (Math.abs(delta) <= radiusTolerance) continue;
      corners.push({
        corner: names[index], outerRadius, innerRadius, expectedRadius: round(expectedRadius), delta: round(delta)
      });
    }
    if (corners.length) nestedRadii.push({
      outerSelector: path(outer), innerSelector: path(inner),
      inset: Object.fromEntries(Object.entries(inset).map(([side, value]) => [side, round(value)])),
      corners
    });
  };
  const radiusLength = (part, axisLength) => part.endsWith("%") ? parseFloat(part) * axisLength / 100 : parseFloat(part);
  const insideSurface = (fragment, rect, radii) => {
    const { left, right, top, bottom, width, height } = rect;
    const corners = radii.map(radius => {
      const [horizontal, vertical = horizontal] = radius.split(/\s+/);
      return [radiusLength(horizontal, width), radiusLength(vertical, height)];
    });
    if (corners.flat().some(value => !Number.isFinite(value))) return false;
    const [tl, tr, br, bl] = corners;
    const scale = Math.min(1, width / (tl[0] + tr[0]), width / (bl[0] + br[0]),
      height / (tl[1] + bl[1]), height / (tr[1] + br[1]));
    const distances = [
      [fragment.left - left, fragment.top - top],
      [right - fragment.right, fragment.top - top],
      [right - fragment.right, bottom - fragment.bottom],
      [fragment.left - left, bottom - fragment.bottom]
    ];
    return corners.every(([horizontal, vertical], index) => {
      const [x, y] = distances[index];
      if (x < -tolerance || y < -tolerance) return false;
      const rx = horizontal * scale;
      const ry = vertical * scale;
      if (rx === 0 || ry === 0 || x >= rx || y >= ry) return true;
      return ((x - rx) / rx) ** 2 + ((y - ry) / ry) ** 2 <= 1;
    });
  };
  const contrast = (element, css, ancestors, fragments) => {
    if (css.textShadow !== "none" || parseFloat(css.webkitTextStrokeWidth) > 0 ||
        (css.webkitTextFillColor && css.webkitTextFillColor !== css.color)) {
      return unknown("text-paint-effect");
    }
    const foreground = color(css.color);
    if (!foreground || foreground[3] !== 1) return unknown("unsupported-foreground");
    if (ancestors.some(node => blockEffects(style(node)))) return unknown("composited-layer");
    if (ancestors.some(hasGeneratedContent)) return unknown("layered-background");

    for (const node of ancestors) {
      const surface = style(node);
      if (surface.backgroundImage !== "none") return unknown("layered-background");
      const background = color(surface.backgroundColor);
      if (!background) return unknown("unsupported-background");
      if (background[3] === 0) continue;
      if (background[3] !== 1) return unknown("translucent-background");
      if (surface.backgroundClip !== "border-box" ||
          surface.display === "contents" || (surface.display === "inline" && node !== element)) {
        return unknown("background-geometry");
      }
      const radii = cornerProperties.map(property => surface[property]);
      const rounded = radii.some(value => value !== "0px");
      if (rounded || (node !== document.body && node !== root)) {
        if (ancestors.some(ancestor => style(ancestor).transform !== "none")) return unknown("background-geometry");
        const surfaceRects = Array.from(node.getClientRects());
        if (fragments.some(fragment => !surfaceRects.some(rect =>
          insideSurface(fragment, rect, radii)))) {
          return unknown("background-geometry");
        }
      }
      const a = luminance(foreground);
      const b = luminance(background);
      return { ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), reason: null };
    }
    return unknown("no-opaque-background");
  };
  const controlsSelector = [
    "a[href]", "area[href]", "button", "input:not([type=hidden])", "select", "textarea",
    "summary", "label[for]", "label:has(input, select, textarea)", "audio[controls]", "video[controls]",
    "[contenteditable]:not([contenteditable=false])",
    ...["button", "link", "checkbox", "radio", "switch", "tab", "textbox", "combobox",
      "listbox", "option", "menuitem", "menuitemcheckbox", "menuitemradio", "slider", "spinbutton",
      "treeitem", "searchbox"].map(role => '[role~="' + role + '"]')
  ].join(",");
  const reviewLimit = 25;
  const scrollRegions = [];
  const repeatedDividers = [];
  const repeatedFrames = [];
  const redundantSeparation = [];
  const accentEdges = [];
  const componentOverflow = [];
  const buttonSizeOutliers = [];
  const iconTextAlignment = [];
  const repeatedContent = [];
  const fixedBottomNavigation = [];
  const reviewElements = [];
  const reviewEntries = new WeakMap();
  const reviewChildren = new Map();
  const reviewedChildCounts = new Map();
  const isScrollRegion = (element, css) => /^(auto|scroll)$/.test(css.overflowY) &&
    element !== scrollRoot && element !== document.body &&
    element.clientWidth > 0 && element.clientHeight > 0 && element.scrollHeight > element.clientHeight &&
    !element.matches("textarea, select, input, button, [contenteditable]:not([contenteditable=false])");
  const recordKind = element => {
    if (element.matches("li, [role~=listitem], [role~=option], [role~=treeitem]")) return "item";
    if (element.matches("tr, [role~=row]")) return "row";
    if (element.matches("article, [role~=article]")) return "article";
    if (element.matches("button, [role~=button]")) return "button";
    if (element.matches("div, section") &&
        (reviewChildren.get(element) || []).some(({ element: child }) =>
          child.matches(controlsSelector + ", h1, h2, h3, h4, h5, h6, [role~=heading]"))) return element.localName;
    return null;
  };
  const scrollRecords = region => {
    let parent = region;
    // Lists often have a block or list wrapper inside the overflow box.
    for (let depth = 0; depth <= 3; depth++) {
      if (reviewedChildCounts.get(parent) !== parent.childElementCount) return [];
      const children = reviewChildren.get(parent) || [];
      const rows = children.filter(({ css }) => !["absolute", "fixed", "sticky"].includes(css.position));
      const collections = rows.filter(({ element }) =>
        element.matches("ul, ol, menu, tbody, [role~=list], [role~=listbox], [role~=rowgroup]"));
      const wrapper = rows.length === 1 ? rows[0] : collections.length === 1 ? collections[0] : null;
      if (wrapper) {
        if (isScrollRegion(wrapper.element, wrapper.css) || transformed(wrapper.css)) return [];
        parent = wrapper.element;
        continue;
      }
      const kind = rows.length && recordKind(rows[0].element);
      const minimum = kind === "item" || kind === "row" || kind === "article" ? 2 : 3;
      if (!kind || rows.length < minimum || rows.some(({ element, css, rect }, index) =>
        recordKind(element) !== kind || css.writingMode !== "horizontal-tb" || transformed(css) ||
        (index > 0 && rect.top < rows[index - 1].rect.bottom - tolerance))) return [];
      return rows;
    }
    return [];
  };
  const inspectScrollRegion = ({ element, rect, ancestors }) => {
    if (scrollRegions.length === reviewLimit) return;
    const rows = ancestors.some(node => transformed(style(node))) ? [] : scrollRecords(element);
    const heights = rows.map(({ element: row, rect, css }) => css.overflowY === "visible"
      ? Math.max(rect.height, row.scrollHeight + rect.height - row.clientHeight)
      : rect.height);
    const sorted = [...heights].sort((a, b) => a - b);
    const middle = Math.floor(sorted.length / 2);
    const typical = sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
    const ancestor = ancestors.slice(1).find(node => isScrollRegion(node, style(node)));
    const { clientWidth, clientHeight, scrollHeight } = element;
    scrollRegions.push({
      selector: path(element), clientWidth, clientHeight, contentHeight: scrollHeight,
      recordCount: heights.length,
      firstRecordHeight: heights.length ? round(heights[0]) : null,
      typicalRecordHeight: heights.length ? round(typical) : null,
      largestRecordHeight: heights.length ? round(sorted[sorted.length - 1]) : null,
      noCompleteItemFits: heights.length ? sorted[0] > clientHeight + tolerance : null,
      scrollableAncestorSelector: ancestor ? path(ancestor) : null,
      ...sidebarRecordFit(element, rect, ancestors, rows, heights)
    });
  };
  const colorDelta = (a, b) => b && a ? Math.max(...a.slice(0, 3).map((channel, index) =>
    Math.abs(channel - b[index]) * a[3])) : 0;
  const backdrop = element => {
    for (let node = element.parentElement; node; node = node.parentElement) {
      const css = style(node);
      const fill = color(css.backgroundColor);
      if (blockEffects(css) || css.backgroundImage !== "none" || !fill) return null;
      if (fill[3] === 0) continue;
      return fill[3] === 1 && css.display !== "contents" ? fill : null;
    }
    return null;
  };
  const sides = ["Top", "Right", "Bottom", "Left"];
  const paintedBorders = (css, behind) => sides.filter(side => {
    const border = color(css["border" + side + "Color"]);
    return css["border" + side + "Style"] !== "hidden" && css["border" + side + "Style"] !== "none" &&
      parseFloat(css["border" + side + "Width"]) > 0 && border?.[3] > 0 &&
      (!behind || colorDelta(border, behind) >= 8);
  });
  const shadowLayers = value => value.match(/(?:[^(),]|\([^)]*\))+/g) || [];
  const outerShadowCount = value => shadowLayers(value).filter(shadow => {
    const paint = shadow.match(/rgba?\([^)]*\)/)?.[0];
    return paint && color(paint)?.[3] >= 0.08 && !/\binset\b/.test(shadow) &&
      (shadow.replace(paint, "").match(/-?[\d.]+px/g) || []).some(length => Math.abs(parseFloat(length)) >= 1);
  }).length;
  const selectedSelector = '[aria-selected="true"], [aria-current]:not([aria-current="false"], [aria-current=""])';
  const cardSelector = 'article, [role~=article], [class~=card]';
  const alertSelector = '[role~=alert], [class~=alert]';
  const forcedColors = window.matchMedia("(forced-colors: active)").matches;
  const accentPaint = (paint, behind) => paint?.[3] > 0 && (!behind || colorDelta(paint, behind) >= 8);
  const narrowEdge = thickness => thickness > 0 && thickness <= 6;
  const inspectAccentEdges = ({ element, css, rect, ancestors }) => {
    if (accentEdges.length >= reviewLimit || forcedColors) return;
    const kind = element.matches(selectedSelector) ? "selected" :
      element.matches(alertSelector) ? "alert" : element.matches(cardSelector) ? "card" : null;
    if (!kind || rect.width < 24 || rect.height < 12 || element.matches(":focus-within") ||
        ancestors.some(node => blockEffects(style(node)) || transformed(style(node))) ||
        css.backgroundImage !== "none" || css.borderImageSource !== "none") return;
    const verticalOnly = kind === "selected";
    const allowed = side => !verticalOnly || side === "Left" || side === "Right";
    const behind = backdrop(element);
    const fill = color(css.backgroundColor);
    const surface = fill?.[3] === 1 ? fill : behind;
    const borders = paintedBorders(css, css.backgroundClip === "border-box" ? surface : behind);
    const cues = [];
    for (const side of borders) {
      const thickness = parseFloat(css["border" + side + "Width"]);
      if (!allowed(side) || !narrowEdge(thickness)) continue;
      const border = css["border" + side + "Color"];
      const otherColors = new Set(borders.filter(other => side !== other).map(other => css["border" + other + "Color"]));
      if (borders.length === 1 || (borders.length === 4 && otherColors.size === 1 && !otherColors.has(border))) {
        cues.push({ source: "border", side: side.toLowerCase(), thickness });
      }
    }
    for (const shadow of shadowLayers(css.boxShadow)) {
      const paint = shadow.match(/rgba?\([^)]*\)/)?.[0];
      if (!paint || !/\binset\b/.test(shadow) || !accentPaint(color(paint), surface)) continue;
      const [x, y, blur = 0, spread = 0] = (shadow.replace(paint, "").match(/-?[\d.]+px/g) || []).map(parseFloat);
      if (blur || spread || Boolean(x) === Boolean(y)) continue;
      const side = x > 0 ? "Left" : x < 0 ? "Right" : y > 0 ? "Top" : "Bottom";
      const thickness = Math.abs(x || y);
      if (allowed(side) && narrowEdge(thickness)) cues.push({ source: "inset-shadow", side: side.toLowerCase(), thickness });
    }
    const positioned = css.position !== "static";
    if (positioned && hasGeneratedContent(element)) {
      for (const source of ["::before", "::after"]) {
        const pseudo = getComputedStyle(element, source);
        // A painted, empty strip anchored to a nearby edge of this element.
        if (pseudo.content !== '""' || pseudo.position !== "absolute" || pseudo.display === "none" ||
            pseudo.visibility !== "visible" || blockEffects(pseudo) || transformed(pseudo) ||
            !accentPaint(color(pseudo.backgroundColor), surface)) continue;
        for (const side of sides) {
          if (!allowed(side)) continue;
          const vertical = side === "Left" || side === "Right";
          const thickness = parseFloat(vertical ? pseudo.width : pseudo.height);
          const length = parseFloat(vertical ? pseudo.height : pseudo.width);
          const offset = parseFloat(pseudo[side.toLowerCase()]);
          if (narrowEdge(thickness) && length >= (vertical ? rect.height : rect.width) / 2 &&
              offset >= -tolerance && offset <= 4) {
            cues.push({ source, side: side.toLowerCase(), thickness });
          }
        }
      }
    }
    if (cues.length) accentEdges.push({
      selector: path(element), kind, cues,
      borderSideCount: borders.length, fillDelta: round(colorDelta(fill, behind))
    });
  };
  const inspectSeparation = ({ element, css, rect, ancestors }) => {
    if (element === root || element === document.body || !element.parentElement ||
        element.namespaceURI !== "http://www.w3.org/1999/xhtml" || element.matches(":focus-within") ||
        ancestors.some(node => blockEffects(style(node))) || css.backgroundImage !== "none" ||
        css.borderImageSource !== "none" || rect.width <= 0 || rect.height <= 0) return null;
    const behind = backdrop(element);
    const fill = color(css.backgroundColor);
    const borderBackdrop = css.backgroundClip === "border-box" && fill?.[3] === 1 ? fill : behind;
    const borders = paintedBorders(css, borderBackdrop);
    const fillDelta = colorDelta(fill, behind);
    const horizontalRule = rect.height <= 3 && (borders.includes("Top") || borders.includes("Bottom") || fillDelta >= 8);
    const horizontalEdge = borders.length === 1 && ["Top", "Bottom"].includes(borders[0]);
    const divider = rect.width >= 24 && rect.width >= element.parentElement.clientWidth * 0.7 &&
      (horizontalRule || horizontalEdge) ? (horizontalRule ? "rule" : borders[0]) : null;
    const borderSideCount = borders.length;
    const frame = borderSideCount === 4 && rect.width >= 24 && rect.height >= 24 &&
      !element.matches(controlsSelector) && !ancestors.slice(1).some(node => node.matches(controlsSelector));
    if (frame && redundantSeparation.length < reviewLimit) {
      const shadowCount = outerShadowCount(css.boxShadow);
      if (fillDelta >= 8 || shadowCount) {
        redundantSeparation.push({ selector: path(element), borderSideCount, fillDelta: round(fillDelta), shadowCount });
      }
    }
    return divider || frame ? { divider, frame } : null;
  };
  const measurements = [];
  const controls = [];
  const seen = new WeakSet();
  const range = document.createRange();
  const headingWrap = [];
  const graphemes = new Intl.Segmenter("und", { granularity: "grapheme" });
  const inspectHeading = (heading, css, ancestors) => {
    if (css.writingMode !== "horizontal-tb" || css.display.includes("flex") || css.display.includes("grid") ||
        parseInt(css.webkitLineClamp, 10) > 0 || ancestors.some(node => transformed(style(node))) ||
        (css.overflowX !== "visible" && heading.scrollWidth > heading.clientWidth) ||
        (css.overflowY !== "visible" && heading.scrollHeight > heading.clientHeight)) return;
    const nodes = [];
    let content = "";
    const walker = document.createTreeWalker(heading, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (hiddenByDisclosure(node)) return NodeFilter.FILTER_REJECT;
        if (node.nodeType === Node.TEXT_NODE) return NodeFilter.FILTER_ACCEPT;
        const childStyle = style(node);
        if (childStyle.display === "none" || Number(childStyle.opacity) === 0 ||
            childStyle.contentVisibility === "hidden") return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    if (hasGeneratedContent(heading)) return;
    for (let node = walker.nextNode(), count = 0; node; node = walker.nextNode()) {
      if (++count > 500) return;
      if (node.nodeType === Node.ELEMENT_NODE) {
        const childStyle = style(node);
        if (node.matches("br, wbr") || !["inline", "contents"].includes(childStyle.display) ||
            childStyle.writingMode !== css.writingMode || childStyle.verticalAlign !== "baseline" ||
            transformed(childStyle) || hasGeneratedContent(node)) return;
        continue;
      }
      const parentStyle = style(node.parentElement);
      if (parentStyle.visibility !== "visible" || !node.data.length) continue;
      const collapsesWhitespace = parentStyle.whiteSpaceCollapse
        ? parentStyle.whiteSpaceCollapse === "collapse"
        : ["normal", "nowrap"].includes(parentStyle.whiteSpace);
      if (/[\u2028\u2029]/u.test(node.data) || (/[\r\n\f]/.test(node.data) && !collapsesWhitespace)) return;
      if (content.length + node.data.length > 2_000) return;
      const start = content.length;
      content += node.data;
      nodes.push({ node, start, end: content.length });
    }
    const lines = [];
    const sharesLine = (a, b) => Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) >
      Math.min(a.bottom - a.top, b.bottom - b.top) / 2;
    let cursor = 0;
    for (const match of content.matchAll(/\S+/gu)) {
      const start = match.index;
      const end = start + match[0].length;
      while (nodes[cursor].end <= start) cursor++;
      const fragments = [];
      for (let index = cursor; nodes[index]?.start < end; index++) {
        const part = nodes[index];
        range.setStart(part.node, Math.max(0, start - part.start));
        range.setEnd(part.node, Math.min(end, part.end) - part.start);
        for (const rect of range.getClientRects()) {
          if (rect.width && rect.height) fragments.push(rect);
        }
      }
      const [first] = fragments;
      if (!first) continue;
      if (!fragments.every(fragment => sharesLine(first, fragment))) return;
      let line = lines[lines.length - 1];
      if (!line || !sharesLine(line, first)) {
        if (line && first.top <= line.top) return;
        line = { top: first.top, bottom: first.bottom, count: 0 };
        lines.push(line);
      }
      line.count++;
      const word = match[0].replace(/^\p{P}+|\p{P}+$/gu, "");
      line.lastWordLength = /\p{L}/u.test(word) ? [...graphemes.segment(word)].length : 0;
    }
    const lastLine = lines[lines.length - 1];
    if (lines.length < 2 || lastLine.count !== 1 ||
        lines[lines.length - 2].count < 2 || lastLine.lastWordLength < 1 || lastLine.lastWordLength > 5) return;
    headingWrap.push({
      selector: path(heading), lineCount: lines.length,
      lastLineWordCount: lastLine.count, lastWordLength: lastLine.lastWordLength
    });
  };
  let inspected = 0;
  let truncated = false;

  for (const scope of scopes) {
    if (seen.has(scope)) continue;
    const walker = document.createTreeWalker(scope, NodeFilter.SHOW_ELEMENT);
    for (let element = scope; element; element = walker.nextNode()) {
      if (seen.has(element)) continue;
      if (inspected === limit) {
        truncated = true;
        break;
      }
      seen.add(element);
      inspected++;
      const parent = element.parentElement;
      reviewedChildCounts.set(parent, (reviewedChildCounts.get(parent) || 0) + 1);
      if (hiddenByDisclosure(element)) continue;
      const css = style(element);
      if (css.visibility !== "visible" || css.display === "none") continue;
      const rect = element.getBoundingClientRect();
      if (css.display !== "contents" && (!rect.width || !rect.height)) continue;
      const ancestors = [];
      for (let node = element; node; node = node.parentElement) ancestors.push(node);
      if (ancestors.some(node => Number(style(node).opacity) === 0 ||
          (node !== element && style(node).contentVisibility === "hidden"))) continue;

      if (css.contentVisibility !== "hidden" && rect.width && rect.height) {
        const entry = { element, css, rect, ancestors };
        reviewElements.push(entry);
        reviewEntries.set(element, entry);
        if (!reviewChildren.has(parent)) reviewChildren.set(parent, []);
        reviewChildren.get(parent).push(entry);
      }

      inspectNestedRadii(element, rect, ancestors);
      if (element.matches("h1, h2, h3, h4, h5, h6, [role~=heading]") && css.contentVisibility !== "hidden") {
        inspectHeading(element, css, ancestors);
      }
      const fragments = [];
      if (css.contentVisibility !== "hidden") {
        for (const child of element.childNodes) {
          if (child.nodeType !== Node.TEXT_NODE || whitespace.test(child.data) || hiddenByDisclosure(child)) continue;
          range.selectNodeContents(child);
          for (const fragment of range.getClientRects()) {
            if (fragment.width && fragment.height) fragments.push(fragment);
          }
        }
      }
      const isControl = rect.width > 0 && rect.height > 0 && element.matches(controlsSelector);
      const entry = reviewEntries.get(element);
      if (entry) Object.assign(entry, { fragments, isControl });
      const { clientWidth, clientHeight } = element;
      const scrollX = clientWidth ? Math.max(0, element.scrollWidth - clientWidth) : 0;
      const scrollY = clientHeight ? Math.max(0, element.scrollHeight - clientHeight) : 0;
      const padding = { top: css.paddingTop, right: css.paddingRight, bottom: css.paddingBottom, left: css.paddingLeft };
      const isLayout = /flex|grid|table/.test(css.display) || scrollX > 0 || scrollY > 0 ||
        css.position === "sticky" || Object.values(padding).some(value => parseFloat(value) > 0);
      if (!isControl && !fragments.length && !isLayout) continue;

      let clippedX = clipAxes(css.overflowX) && scrollX > 0;
      let clippedY = clipAxes(css.overflowY) && scrollY > 0;
      // The CSS overflow box is approximate under transforms and positioning.
      for (const node of ancestors) {
        if (node === scrollRoot) continue;
        const clipping = style(node);
        if (!clipAxes(clipping.overflowX) && !clipAxes(clipping.overflowY)) continue;
        const box = node.getBoundingClientRect();
        const left = box.left + node.clientLeft;
        const top = box.top + node.clientTop;
        const subjects = isControl && node !== element ? [rect, ...fragments] : fragments;
        if (node.clientWidth && clipAxes(clipping.overflowX)) {
          clippedX ||= subjects.some(item =>
            item.left < left - tolerance || item.right > left + node.clientWidth + tolerance);
        }
        if (node.clientHeight && clipAxes(clipping.overflowY)) {
          clippedY ||= subjects.some(item =>
            item.top < top - tolerance || item.bottom > top + node.clientHeight + tolerance);
        }
      }

      const vertical = /vertical|sideways/.test(css.writingMode);
      const lineStarts = fragments.map(fragment => vertical ? fragment.left : fragment.top).sort((a, b) => a - b);
      const lines = lineStarts.filter((value, index) => index === 0 || value - lineStarts[index - 1] > 1).length;
      const text = fragments.length ? {
        lines,
        writingMode: css.writingMode,
        fontSize: css.fontSize,
        fontWeight: css.fontWeight,
        lineHeight: css.lineHeight,
        contrast: contrast(element, css, ancestors, fragments)
      } : null;
      const ellipsis = (css.textOverflow.split(/\s+/).includes("ellipsis") &&
        (vertical ? clipAxes(css.overflowY) && scrollY > 0 : clipAxes(css.overflowX) && scrollX > 0)) ||
        (parseInt(css.webkitLineClamp, 10) > 0 && (vertical ? clippedX : clippedY));
      const control = isControl ? {
        bounds: bounds(rect),
        disabled: element.matches(":disabled") || ancestors.some(node => node.getAttribute("aria-disabled") === "true" || node.hasAttribute("inert")),
        pointerEvents: css.pointerEvents !== "none",
        nearest: null
      } : null;
      const flags = [];
      if (scrollX) flags.push("overflow-x");
      if (scrollY) flags.push("overflow-y");
      if (clippedX) flags.push("clipping-x");
      if (clippedY) flags.push("clipping-y");
      if (ellipsis) flags.push("possible-ellipsis");
      if (control && !control.disabled && control.pointerEvents &&
          (rect.width < minTarget || rect.height < minTarget)) flags.push("small-target");
      if (text && text.contrast.ratio !== null) {
        const size = parseFloat(text.fontSize);
        const large = size >= 24 || (size >= 56 / 3 && Number(text.fontWeight) >= 700);
        if (text.contrast.ratio < (large ? 3 : 4.5)) flags.push("low-text-contrast");
      }
      const measurement = {
        selector: path(element),
        kind: control ? "control" : text ? "text" : "layout",
        rect: bounds(rect),
        layout: { display: css.display, padding, gap: { row: css.rowGap, column: css.columnGap } },
        overflow: { x: css.overflowX, y: css.overflowY, scrollX, scrollY, clippedX, clippedY, ellipsis },
        text,
        control,
        flags
      };
      measurements.push(measurement);
      if (control && !control.disabled && control.pointerEvents) {
        const labelFor = element.matches("label") ? element.control : null;
        controls.push({ element, rect, measurement, labelFor });
      }
    }
    if (truncated) break;
  }

  const geometryThreshold = 2;
  const edgesOf = rects => ({
    left: Math.min(...rects.map(rect => rect.left)),
    right: Math.max(...rects.map(rect => rect.right)),
    top: Math.min(...rects.map(rect => rect.top)),
    bottom: Math.max(...rects.map(rect => rect.bottom))
  });
  const clientBox = (element, rect = element.getBoundingClientRect()) => {
    const left = rect.left + element.clientLeft;
    const top = rect.top + element.clientTop;
    return { left, top, right: left + element.clientWidth, bottom: top + element.clientHeight };
  };
  const intersect = (a, b) => ({
    left: Math.max(a.left, b.left), top: Math.max(a.top, b.top),
    right: Math.min(a.right, b.right), bottom: Math.min(a.bottom, b.bottom)
  });
  const overlaps = box => box.right - box.left > geometryThreshold && box.bottom - box.top > geometryThreshold;
  const verticalScroller = value => /^(auto|scroll)$/.test(value);
  const horizontalCenter = rect => (rect.left + rect.right) / 2;
  const verticalCenter = rect => (rect.top + rect.bottom) / 2;
  const navigationSelector = "nav, [role~=navigation], [role~=tablist]";
  const sidebarSelector = "aside, [role~=complementary], [class~=sidebar]";
  const buttonSelector = "button, input[type=button], input[type=submit], input[type=reset], [role~=button]";
  const isLayer = css => ["absolute", "fixed", "sticky"].includes(css.position);
  const activeControl = ({ element, css, isControl, ancestors }) => isControl &&
    css.pointerEvents !== "none" && !element.matches(":disabled") &&
    !ancestors.some(node => node.getAttribute("aria-disabled") === "true" || node.hasAttribute("inert"));

  const sidebarRecordFit = (region, rect, ancestors, rows, heights) => {
    const sidebar = ancestors.find(node => node.matches(sidebarSelector));
    if (!sidebar || rows.length < 2 || rows.some(({ element }) => incompleteSubtree.has(element))) return {};
    const box = clientBox(region, rect);
    let top = box.top;
    let bottom = box.bottom;
    for (const node of ancestors.slice(1)) {
      if (node === scrollRoot || node === document.body || style(node).overflowY === "visible") continue;
      const clip = clientBox(node);
      top = Math.max(top, clip.top);
      bottom = Math.min(bottom, clip.bottom);
    }
    // Ignore the regional scroll position. A full-width sticky bar consumes its
    // band when pinned, even when its natural position is outside that band.
    for (const { element, css, rect: bar, ancestors: barAncestors } of reviewElements) {
      if (css.position !== "sticky" || !barAncestors.includes(region) || element === region ||
          rows.some(({ element: row }) => row.contains(element)) ||
          barAncestors.slice(1, barAncestors.indexOf(region)).some(node => verticalScroller(style(node).overflowY)) ||
          bar.left > box.left + geometryThreshold || bar.right < box.right - geometryThreshold ||
          (!surfacePaint(css) && !element.matches("header, footer, " + navigationSelector))) continue;
      if (css.top !== "auto") top = Math.max(top, box.top + parseFloat(css.top) + bar.height);
      if (css.bottom !== "auto") bottom = Math.min(bottom, box.bottom - parseFloat(css.bottom) - bar.height);
    }
    const usableHeight = Math.max(0, bottom - top);
    let recordWithActionsCount = 0;
    const spans = rows.map(({ element: row, rect: rowRect }, index) => {
      const actions = reviewElements.filter(entry => entry.element !== row && activeControl(entry) &&
        entry.ancestors.includes(row) && !entry.ancestors.slice(0, entry.ancestors.indexOf(row))
          .some(node => ["fixed", "sticky"].includes(style(node).position)));
      if (actions.length || activeControl(reviewEntries.get(row))) recordWithActionsCount++;
      const actionBoxes = edgesOf([rowRect, ...actions.map(action => action.rect)]);
      return Math.max(heights[index], Math.max(rowRect.top + heights[index], actionBoxes.bottom) - actionBoxes.top);
    });
    const sorted = [...spans].sort((a, b) => a - b);
    const typical = sorted.length % 2 ? sorted[Math.floor(sorted.length / 2)] :
      (sorted[sorted.length / 2 - 1] + sorted[sorted.length / 2]) / 2;
    return {
      sidebarRecordFit: {
        sidebarSelector: path(sidebar), usableHeight: round(usableHeight),
        obscuredHeight: round(region.clientHeight - usableHeight), recordWithActionsCount,
        typicalRecordAndActionsHeight: round(typical),
        noCompleteRecordAndActionsFit: sorted[0] > usableHeight + geometryThreshold,
        typicalRecordAndActionsFits: typical <= usableHeight + geometryThreshold
      }
    };
  };

  const localComponents = new Map();
  const componentSelector = [
    "article", "aside", "fieldset", "li", "dialog", "[role~=article]", "[role~=listitem]",
    "[role~=dialog]", "[class~=card]", "[class~=panel]", controlsSelector
  ].join(",");
  const inspectComponentOverflow = ({ element, css, rect, ancestors, fragments, isControl }) => {
    if (css.writingMode !== "horizontal-tb" || ancestors.some(node => transformed(style(node))) ||
        (!isControl && !fragments.length)) return;
    const crossing = { x: null, y: null };
    const textOverflow = ancestors.some(node => /\bellipsis\b/.test(style(node).textOverflow) ||
      parseInt(style(node).webkitLineClamp, 10) > 0);
    for (const node of ancestors) {
      if (node === scrollRoot || node === document.body || node === root) break;
      const boxStyle = style(node);
      if (["fixed", "absolute"].includes(boxStyle.position)) break;
      if (boxStyle.display === "contents" || boxStyle.display === "inline") continue;
      const subjects = isControl && node !== element ? [rect, ...fragments] : fragments;
      if (!subjects.length || !node.clientWidth || !node.clientHeight) continue;
      const boundary = clientBox(node);
      const content = edgesOf(subjects);
      for (const axis of ["x", "y"]) {
        if (crossing[axis] !== null) continue;
        const overflow = axis === "x" ? boxStyle.overflowX : boxStyle.overflowY;
        if (verticalScroller(overflow)) {
          crossing[axis] = false;
          continue;
        }
        const clipped = clipAxes(overflow);
        const local = node.matches(componentSelector) || /flex|grid/.test(boxStyle.display) || surfacePaint(boxStyle);
        if (!clipped && !local) continue;
        if (!clipped && axis === "y" && !node.matches(componentSelector)) continue;
        const excess = axis === "x" ? Math.max(boundary.left - content.left, content.right - boundary.right) :
          Math.max(boundary.top - content.top, content.bottom - boundary.bottom);
        if (excess <= geometryThreshold) continue;
        if (textOverflow && !(isControl && node !== element)) {
          crossing[axis] = false;
          continue;
        }
        crossing[axis] = true;
        const key = path(node) + axis;
        if (!localComponents.has(key) && localComponents.size < reviewLimit) {
          localComponents.set(key, {
            selector: path(node), axis, clipped, largestExcess: 0, count: 0, samples: []
          });
        }
        const result = localComponents.get(key);
        if (!result) continue;
        result.largestExcess = Math.max(result.largestExcess, round(excess));
        result.count++;
        if (result.samples.length < 3) result.samples.push({ selector: path(element), kind: isControl ? "control" : "text" });
      }
      if (crossing.x !== null && crossing.y !== null) break;
    }
  };

  const incompleteSubtree = new WeakSet();
  for (const { element, ancestors } of reviewElements) {
    if ((reviewedChildCounts.get(element) || 0) !== element.childElementCount) {
      for (const node of ancestors) incompleteSubtree.add(node);
    }
  }
  const median = numbers => {
    const sorted = [...numbers].sort((a, b) => a - b);
    const middle = Math.floor(sorted.length / 2);
    return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
  };
  const oneLine = fragments => fragments.every(fragment =>
    Math.abs(verticalCenter(fragment) - verticalCenter(fragments[0])) <= geometryThreshold);
  const meaningfulImage = ({ element, rect }) => element instanceof HTMLImageElement &&
    element.complete && element.naturalWidth > 0 && rect.width >= 32 && rect.height >= 32;
  const iconSelector = "svg, img, [role~=img]";
  const labelGeometry = new Map();
  for (const entry of reviewElements) {
    const { element, ancestors, rect, fragments } = entry;
    const control = ancestors.find(node => node.matches(buttonSelector + ", a[href], [role~=tab]"));
    if (!control || incompleteSubtree.has(control)) continue;
    if (!labelGeometry.has(control)) labelGeometry.set(control, { text: [], icons: [] });
    const label = labelGeometry.get(control);
    if (element !== control && element.matches(iconSelector) &&
        !ancestors.slice(1, ancestors.indexOf(control)).some(node => node.matches(iconSelector))) {
      label.icons.push(entry);
    }
    if (fragments.length && !ancestors.slice(0, ancestors.indexOf(control)).some(node => node.matches(iconSelector)) &&
        rect.width > 1 && rect.height > 1) label.text.push(...fragments);
  }
  for (const [element, { text, icons }] of labelGeometry) {
    if (iconTextAlignment.length === reviewLimit) break;
    if (icons.length !== 1 || !text.length || !oneLine(text)) continue;
    const control = reviewEntries.get(element);
    const icon = icons[0];
    if (!control || control.css.writingMode !== "horizontal-tb" || meaningfulImage(icon) ||
        control.ancestors.some(node => transformed(style(node)))) continue;
    const fontSize = parseFloat(control.css.fontSize);
    if (icon.rect.height > fontSize * 2 || icon.rect.width > fontSize * 2) continue;
    const label = edgesOf(text);
    if (label.right > icon.rect.left + tolerance && icon.rect.right > label.left + tolerance) continue;
    const centerOffset = verticalCenter(icon.rect) - verticalCenter(label);
    if (Math.abs(centerOffset) <= Math.max(3, fontSize * 0.2)) continue;
    iconTextAlignment.push({
      selector: path(element), iconSelector: path(icon.element),
      iconBounds: bounds(icon.rect), labelCenterY: round(verticalCenter(label)),
      verticalCenterOffset: round(centerOffset)
    });
  }

  const inspectPeerButtons = (parent, children) => {
    if (buttonSizeOutliers.length === reviewLimit || reviewedChildCounts.get(parent) !== parent.childElementCount) return;
    const groups = new Map();
    for (const entry of children) {
      const { element, css, rect, ancestors } = entry;
      if (!element.matches(buttonSelector) || !activeControl(entry) || incompleteSubtree.has(element) ||
          ancestors.some(node => transformed(style(node))) || css.writingMode !== "horizontal-tb" || isLayer(css) ||
          element.matches(selectedSelector + ', [aria-pressed=true], [aria-busy=true]')) continue;
      const { text, icons } = labelGeometry.get(element) || { text: [], icons: [] };
      if ((text.length && !oneLine(text)) || (!text.length && !icons.length) || icons.length > 1) continue;
      const label = edgesOf([...text, ...icons.map(icon => icon.rect)]);
      const labelWidth = label.right - label.left;
      if (labelWidth > rect.width + geometryThreshold) continue;
      const key = [element.localName, element.type, css.fontSize, css.fontWeight, css.backgroundColor,
        css.backgroundImage, css.color, css.borderTopStyle, text.length > 0, icons.length].join("|");
      if (!groups.has(key)) groups.set(key, []);
      const rows = groups.get(key);
      let row = rows.find(group => {
        const first = group[0].rect;
        return Math.min(first.bottom, rect.bottom) - Math.max(first.top, rect.top) >=
          Math.min(first.height, rect.height) / 2;
      });
      if (!row) {
        row = [];
        rows.push(row);
      }
      row.push({ element, rect, labelWidth, chromeWidth: rect.width - labelWidth });
    }
    for (const rows of groups.values()) {
      for (const row of rows) {
        if (row.length < 3) continue;
        const heights = row.map(({ rect }) => rect.height);
        const widths = row.map(({ rect }) => rect.width);
        const labels = row.map(({ labelWidth }) => labelWidth);
        const compareOuterWidth = Math.max(...labels) - Math.min(...labels) <= geometryThreshold;
        const height = median(heights);
        const width = median(widths);
        const chrome = median(row.map(({ chromeWidth }) => chromeWidth));
        const meaningful = (delta, reference) => Math.abs(delta) > Math.max(4, reference * 0.12);
        for (const [index, peer] of row.entries()) {
          if (buttonSizeOutliers.length === reviewLimit) return;
          const peers = row.filter((_, other) => other !== index);
          const heightOutlier = meaningful(peer.rect.height - height, height) &&
            peers.filter(other => Math.abs(other.rect.height - height) <= geometryThreshold).length > row.length / 2;
          // Equal outer widths are expected for stretched groups. For naturally
          // variable labels, compare the remaining horizontal space instead.
          const widthOutlier = meaningful(peer.rect.width - width, width) && (compareOuterWidth ||
            meaningful(peer.chromeWidth - chrome, width)) && peers.filter(other =>
            compareOuterWidth ? Math.abs(other.rect.width - width) <= geometryThreshold :
              Math.abs(other.chromeWidth - chrome) <= geometryThreshold).length > row.length / 2;
          if (!heightOutlier && !widthOutlier) continue;
          buttonSizeOutliers.push({
            selector: path(peer.element), groupSelector: path(parent), peerCount: peers.length,
            size: { width: round(peer.rect.width), height: round(peer.rect.height) },
            peerMedian: { width: round(width), height: round(height), horizontalSpace: round(chrome) },
            horizontalSpace: round(peer.chromeWidth), widthOutlier, heightOutlier,
            peerSelectors: peers.slice(0, 3).map(other => path(other.element))
          });
        }
      }
    }
  };

  const repeatRecordSelector = "li, [role~=listitem], article, [role~=article], tr, [role~=row], [class~=card]";
  const inspectRepeatedContent = (parent, children) => {
    if (repeatedContent.length === reviewLimit || children.length < 3 ||
        reviewedChildCounts.get(parent) !== parent.childElementCount ||
        parent.closest(navigationSelector + ", [role~=listbox], [role~=menu], [role~=tree]")) return;
    const records = children.filter(({ element, css }) => !isLayer(css) &&
      !incompleteSubtree.has(element) && element.matches(repeatRecordSelector));
    if (records.length < 3) return;
    const groups = { text: new Map(), image: new Map() };
    const add = (kind, key, record, sample) => {
      if (!groups[kind].has(key)) groups[kind].set(key, []);
      groups[kind].get(key).push({ record, sample });
    };
    for (const { element: record } of records) {
      const parts = [];
      const images = [];
      let size = 0;
      for (const entry of reviewElements) {
        if (!entry.ancestors.includes(record)) continue;
        if (meaningfulImage(entry) && entry.element.currentSrc.length <= 4096) images.push(entry.element);
        if (!entry.fragments.length || size > 1000 || entry.ancestors.slice(0, entry.ancestors.indexOf(record))
          .some(node => node.matches(buttonSelector + ", [aria-hidden=true]"))) continue;
        for (const node of entry.element.childNodes) {
          if (node.nodeType !== Node.TEXT_NODE || whitespace.test(node.data)) continue;
          size += node.data.length;
          if (size > 1000) break;
          parts.push(node.data);
        }
      }
      const type = recordKind(record) || record.localName;
      const normalized = size <= 1000 ? parts.join(" ").normalize("NFC").replace(/\s+/gu, " ").trim() : "";
      if (normalized.length >= 8 && /[\p{L}\p{N}]/u.test(normalized)) {
        add("text", type + "|" + normalized, record, record);
      }
      for (const [index, image] of images.entries()) {
        if (image.currentSrc) add("image", type + "|" + index + "|" + image.currentSrc, record, image);
      }
    }
    for (const [kind, matches] of Object.entries(groups)) {
      for (const members of matches.values()) {
        if (repeatedContent.length === reviewLimit) return;
        if (members.length < 3) continue;
        repeatedContent.push({
          selector: path(parent), kind, count: members.length,
          sampleSelectors: members.slice(0, 3).map(({ sample }) => path(sample))
        });
      }
    }
  };


  const viewportBox = { left: 0, top: 0, right: innerWidth, bottom: innerHeight };
  const navLayers = new Set();
  const inspectFixedBottomNavigation = entry => {
    const { element } = entry;
    if (fixedBottomNavigation.length === reviewLimit || !element.matches(navigationSelector)) return;
    const layer = entry.ancestors.find(node => style(node).position === "fixed");
    if (!layer || navLayers.has(layer) || entry.ancestors.slice(entry.ancestors.indexOf(layer) + 1)
      .some(node => {
        const css = style(node);
        return transformed(css) || css.filter !== "none" || /paint|layout|strict|content/.test(css.contain);
      })) return;
    const layerBox = layer.getBoundingClientRect();
    if (layerBox.bottom < innerHeight - geometryThreshold || layerBox.top < innerHeight / 2 ||
        layerBox.width < innerWidth * 0.6) return;
    const band = intersect(layerBox, viewportBox);
    if (!overlaps(band)) return;
    navLayers.add(layer);
    const covered = [];
    const finalItems = new Map();
    const isHitByLayer = box => {
      const x = horizontalCenter(box);
      const y = verticalCenter(box);
      return layer.contains(document.elementFromPoint(x, y));
    };
    const shiftUp = (box, delta) => ({
      left: box.left, right: box.right, top: box.top - delta, bottom: box.bottom - delta
    });
    for (const subject of reviewElements) {
      const { element: target, rect, ancestors, fragments } = subject;
      const control = activeControl(subject);
      if ((!control && (!fragments.length || ancestors.slice(1).some(node => {
        const parent = reviewEntries.get(node);
        return parent && activeControl(parent);
      }))) || layer.contains(target) || target.contains(layer) ||
          ancestors.some(node => ["fixed", "sticky"].includes(style(node).position) || transformed(style(node)))) continue;
      const region = ancestors.slice(1).find(node => isScrollRegion(node, style(node))) || scrollRoot;
      const clipping = ancestors.slice(1).filter(node => node !== scrollRoot && node !== document.body &&
        (style(node).overflowX !== "visible" || style(node).overflowY !== "visible"));
      const clipSubject = (box, delta = 0) => {
        for (const node of clipping) {
          const css = style(node);
          const boundary = shiftUp(clientBox(node), node === region || !region.contains(node) ? 0 : delta);
          if (css.overflowX !== "visible") {
            box.left = Math.max(box.left, boundary.left);
            box.right = Math.min(box.right, boundary.right);
          }
          if (css.overflowY !== "visible") {
            box.top = Math.max(box.top, boundary.top);
            box.bottom = Math.min(box.bottom, boundary.bottom);
          }
        }
        return box;
      };
      const boxes = control ? [rect] : fragments;
      let overlapHeight = 0;
      for (const box of boxes) {
        const overlap = intersect(clipSubject(shiftUp(box, 0)), band);
        if (overlaps(overlap) && isHitByLayer(overlap)) {
          overlapHeight = Math.max(overlapHeight, overlap.bottom - overlap.top);
        }
      }
      if (overlapHeight) covered.push({ selector: path(target), kind: control ? "control" : "text",
        overlapHeight: round(overlapHeight) });

      // Project the lowest meaningful subject in each scroll area to its lower
      // scroll limit. Nested horizontal scrollers and incomplete scopes are
      // skipped for this estimate. No scroll position is changed.
      if (truncated || region === scrollRoot && selector !== undefined ||
          region !== scrollRoot && (!reviewEntries.has(region) || incompleteSubtree.has(region)) ||
          clipping.some(node => node !== region && isScrollRegion(node, style(node)))) continue;
      const remaining = Math.max(0, region.scrollHeight - region.clientHeight - region.scrollTop);
      if (!remaining) continue;
      const lowest = Math.max(...boxes.map(box => box.bottom));
      const last = finalItems.get(region);
      if (last && lowest < last.bottom - tolerance) continue;
      let projectedHeight = 0;
      for (const box of boxes) {
        const overlap = intersect(clipSubject(shiftUp(box, remaining), remaining), band);
        if (overlaps(overlap) && isHitByLayer(overlap)) {
          projectedHeight = Math.max(projectedHeight, overlap.bottom - overlap.top);
        }
      }
      if (last && lowest <= last.bottom + tolerance && (last.kind === "control" || !control) &&
          last.overlapHeight >= projectedHeight) continue;
      finalItems.set(region, {
        selector: path(target), bottom: lowest, kind: control ? "control" : "text",
        overlapHeight: round(projectedHeight), scrollRemaining: round(remaining)
      });
    }
    const endOfScroll = [...finalItems.entries()].filter(([, result]) => result.overlapHeight > 0).slice(0, 3)
      .map(([region, { selector, kind, overlapHeight, scrollRemaining }]) => ({
        selector, kind, overlapHeight, scrollRemaining,
        scrollRegionSelector: region === scrollRoot ? null : path(region)
      }));
    if (covered.length || endOfScroll.length) {
      fixedBottomNavigation.push({
        selector: path(element), layerSelector: path(layer), bounds: bounds(layerBox),
        coveredCount: covered.length, covered: covered.slice(0, 3), endOfScroll
      });
    }
  };

  const separation = new Map();
  for (const entry of reviewElements) {
    const { element, css } = entry;
    if (isScrollRegion(element, css)) inspectScrollRegion(entry);
    inspectComponentOverflow(entry);
    inspectFixedBottomNavigation(entry);
    inspectAccentEdges(entry);
    const paint = inspectSeparation(entry);
    if (paint) separation.set(element, paint);
  }
  componentOverflow.push(...localComponents.values());
  const reportRepeated = (signals, parent, members) => {
    if (members.length < 3 || signals.length === reviewLimit) return;
    signals.push({ selector: path(parent), count: members.length, sampleSelectors: members.slice(0, 3).map(path) });
  };
  for (const [parent, children] of reviewChildren) {
    if (!parent) continue;
    inspectPeerButtons(parent, children);
    inspectRepeatedContent(parent, children);
    const dividers = new Map();
    const frames = [];
    for (const { element } of children) {
      const paint = separation.get(element);
      if (paint?.frame) frames.push(element);
      if (!paint?.divider) continue;
      if (!dividers.has(paint.divider)) dividers.set(paint.divider, []);
      dividers.get(paint.divider).push(element);
    }
    reportRepeated(repeatedFrames, parent, frames);
    for (const members of dividers.values()) reportRepeated(repeatedDividers, parent, members);
  }

  for (let i = 0; i < controls.length; i++) {
    const a = controls[i];
    for (let j = i + 1; j < controls.length; j++) {
      const b = controls[j];
      if (a.element.contains(b.element) || b.element.contains(a.element) ||
          a.labelFor === b.element || b.labelFor === a.element) continue;
      const x = Math.max(a.rect.left, b.rect.left) - Math.min(a.rect.right, b.rect.right);
      const y = Math.max(a.rect.top, b.rect.top) - Math.min(a.rect.bottom, b.rect.bottom);
      const gap = round(Math.hypot(Math.max(0, x), Math.max(0, y)));
      const overlap = x < -tolerance && y < -tolerance;
      for (const [current, other] of [[a, b], [b, a]]) {
        const nearest = current.measurement.control.nearest;
        if (!nearest || gap < nearest.gap || (overlap && !nearest.overlap && gap === nearest.gap)) {
          current.measurement.control.nearest = { selector: other.measurement.selector, gap, overlap };
        }
      }
    }
    if (a.measurement.control.nearest?.overlap) a.measurement.flags.push("overlapping-controls");
  }

  return {
    viewport: viewportGeometry(),
    pageOverflowX: Math.max(0, scrollRoot.scrollWidth - scrollRoot.clientWidth),
    inspected,
    truncated,
    minTarget,
    measurements,
    reviewSignals: {
      nestedRadii, headingWrap, scrollRegions, repeatedDividers, repeatedFrames, redundantSeparation, accentEdges,
      componentOverflow, buttonSizeOutliers, iconTextAlignment, repeatedContent, fixedBottomNavigation
    },
    ...primary
  };
}
