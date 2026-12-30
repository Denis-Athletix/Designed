(options = {}) => {
  // Snapshot this document's light DOM in CSS pixels. Range and box geometry
  // supply review hints, without sampling pixels or testing pointer activation.
  const { selector, minTarget = 24, limit = 500, primarySelector, primaryOnly = false, compareNeighbors = false, compareCorners = false } = options;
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
  const clippedVisibleBox = element => {
    if (hiddenByDisclosure(element)) return null;
    if (element.checkVisibility && !element.checkVisibility({
      checkOpacity: true, checkVisibilityCSS: true, contentVisibilityAuto: true
    })) return null;
    const rect = element.getBoundingClientRect();
    if (style(element).visibility !== "visible" || !rect.width || !rect.height) return null;
    let left = Math.max(rect.left, 0);
    let top = Math.max(rect.top, 0);
    let right = Math.min(rect.right, innerWidth);
    let bottom = Math.min(rect.bottom, innerHeight);
    for (let node = element; node && left < right && top < bottom; node = node.parentElement) {
      const css = style(node);
      if (Number(css.opacity) === 0 || (node !== element && css.contentVisibility === "hidden")) return null;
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
    return left < right && top < bottom ? { rect, left, top, width: right - left, height: bottom - top } : null;
  };
  let primaryElement;
  const primaryAction = () => {
    let candidates;
    try {
      candidates = document.querySelectorAll(primarySelector);
    } catch {
      return unverified("invalid-selector");
    }
    let match;
    for (const element of candidates) {
      const box = clippedVisibleBox(element);
      if (!box) continue;
      if (match) return unverified("ambiguous");
      match = { element, rect: bounds(box.rect) };
    }
    if (!match) return unverified("missing");
    primaryElement = match.element;
    return { status: "measured", rect: match.rect };
  };
  const primary = primarySelector === undefined ? {} : { primaryAction: primaryAction() };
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
  const samplePrimaryNeighbors = () => {
    const parent = primaryElement?.parentElement;
    if (!parent) return unverified("primary-action-unavailable");
    if (parent === root || parent === document.body || parent.childElementCount > 17 ||
        style(parent).display === "contents") return unverified("no-bounded-action-group");
    const participation = element => {
      const css = style(element);
      return css.display !== "contents" && !["absolute", "fixed", "sticky"].includes(css.position);
    };
    if (!participation(primaryElement)) return unverified("action-outside-layout");
    const neighbors = [];
    for (const element of parent.children) {
      if (element === primaryElement || !participation(element)) continue;
      const box = clippedVisibleBox(element);
      if (!box) continue;
      const kind = element.matches("button, input[type=button], input[type=submit], input[type=reset], [role~=button]") ? "button" :
        element.matches("a[href], [role~=link]") ? "link" :
        element.matches("input, select, textarea") ? "field" : "other";
      neighbors.push({ selector: path(element), kind, rect: bounds(box.rect) });
    }
    if (!neighbors.length) return unverified("no-visible-neighbors");
    const scrollOffsets = [];
    for (let node = parent; node && node !== scrollRoot; node = node.parentElement) {
      scrollOffsets.push([round(node.scrollLeft), round(node.scrollTop)]);
    }
    return {
      status: "measured", groupSelector: path(parent), actionSelector: path(primaryElement),
      groupChildCount: parent.childElementCount, scrollOffsets, neighbors
    };
  };
  const neighborSample = compareNeighbors ? { primaryNeighbors: samplePrimaryNeighbors() } : {};
  if (primaryElement && compareNeighbors) {
    neighborSample.primaryScrollOffsets = [];
    for (let node = primaryElement.parentElement; node && node !== scrollRoot; node = node.parentElement) {
      if (node.scrollLeft || node.scrollTop) {
        neighborSample.primaryScrollOffsets.push([round(node.scrollLeft), round(node.scrollTop)]);
      }
    }
  }
  if (primaryOnly) return { viewport: viewportGeometry(), ...primary, ...neighborSample };

  let scopes;
  try {
    scopes = selector === undefined ? [document.body || root] : document.querySelectorAll(selector);
  } catch {
    throw new Error("Invalid scope selector");
  }
  if (!scopes.length) throw new Error("Scope selector matched no elements");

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
  const nestedFrames = [];
  const redundantSelection = [];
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
  const shadowLayers = value => (value.match(/(?:[^(),]|\([^)]*\))+/g) || []).flatMap(shadow => {
    const paint = shadow.match(/rgba?\([^)]*\)/)?.[0];
    const rgba = paint && color(paint);
    if (!rgba) return [];
    const [x, y, blur = 0, spread = 0] = (shadow.replace(paint, "").match(/-?[\d.]+px/g) || []).map(parseFloat);
    return [{ rgba, x, y, blur, spread, inset: /\binset\b/.test(shadow) }];
  });
  const outerShadowCount = value => shadowLayers(value).filter(({ rgba, x, y, blur, inset }) =>
    rgba[3] >= 0.08 && !inset && Math.max(Math.abs(x), Math.abs(y), blur) >= 1).length;
  const selectedSelector = '[aria-selected="true"], [aria-current]:not([aria-current="false"], [aria-current=""])';
  const cardSelector = 'article, [role~=article], [class~=card]';
  const alertSelector = '[role~=alert], [class~=alert]';
  const forcedColors = window.matchMedia("(forced-colors: active)").matches;
  const accentPaint = (paint, behind) => paint?.[3] > 0 && (!behind || colorDelta(paint, behind) >= 8);
  const narrowEdge = thickness => thickness > 0 && thickness <= 6;
  const pixelValue = value => /^-?[\d.]+px$/.test(value) ? parseFloat(value) : NaN;
  const measurablePaint = ({ element, css, ancestors }) =>
    element.namespaceURI === "http://www.w3.org/1999/xhtml" && !element.matches(":focus-within") &&
    !ancestors.some(node => blockEffects(style(node)) || transformed(style(node))) &&
    css.backgroundImage === "none" && css.borderImageSource === "none";
  const fullyVisibleBox = (element, rect) => {
    const box = clippedVisibleBox(element);
    return box && box.width >= rect.width - tolerance && box.height >= rect.height - tolerance;
  };
  const separationPaint = ({ element, css }) => {
    const behind = backdrop(element);
    const fill = color(css.backgroundColor);
    const surface = fill?.[3] === 1 ? fill : behind;
    const borders = paintedBorders(css, css.backgroundClip === "border-box" ? surface : behind);
    return { behind, fill, surface, borders, fillDelta: round(colorDelta(fill, behind)) };
  };
  const inspectEdgePaint = (entry, kind, { surface, borders }) => {
    const { element, css, rect } = entry;
    const allowed = side => kind !== "selected" || side === "Left" || side === "Right";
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
    for (const { rgba, x, y, blur, spread, inset } of shadowLayers(css.boxShadow)) {
      if (!inset || blur || spread || Boolean(x) === Boolean(y) || !accentPaint(rgba, surface)) continue;
      const side = x > 0 ? "Left" : x < 0 ? "Right" : y > 0 ? "Top" : "Bottom";
      const thickness = Math.abs(x || y);
      if (allowed(side) && narrowEdge(thickness)) cues.push({ source: "inset-shadow", side: side.toLowerCase(), thickness });
    }
    if (css.position !== "static" && hasGeneratedContent(element)) {
      for (const source of ["::before", "::after"]) {
        const pseudo = getComputedStyle(element, source);
        // A painted strip anchored to exactly one nearby edge of its containing box.
        if (pseudo.content !== '""' || pseudo.position !== "absolute" || pseudo.display === "none" ||
            pseudo.visibility !== "visible" || blockEffects(pseudo) || transformed(pseudo) ||
            pseudo.backgroundImage !== "none" || pseudo.borderImageSource !== "none") continue;
        const background = color(pseudo.backgroundColor);
        const filled = accentPaint(background, surface);
        const borderSides = sides.filter(side => parseFloat(pseudo["border" + side + "Width"]) > 0);
        const borderSide = borderSides[0];
        const singleBorder = background?.[3] === 0 && borderSides.length === 1 && paintedBorders(pseudo, surface).includes(borderSide);
        if (!filled && !singleBorder) continue;
        const plausibleEdges = sides.flatMap(side => {
          if (!allowed(side) || (singleBorder && side !== borderSide)) return [];
          const vertical = side === "Left" || side === "Right";
          const boxLength = vertical ? rect.height : rect.width;
          const thickness = pixelValue(singleBorder ? pseudo["border" + side + "Width"] :
            vertical ? pseudo.width : pseudo.height);
          const length = pixelValue(vertical ? pseudo.height : pseudo.width);
          const offset = pixelValue(pseudo[side.toLowerCase()]);
          const uncountedPaint = filled && pseudo.boxSizing !== "border-box" &&
            (vertical ? ["Left", "Right"] : ["Top", "Bottom"]).some(edge =>
              parseFloat(pseudo["padding" + edge]) || parseFloat(pseudo["border" + edge + "Width"]));
          if (!narrowEdge(thickness) || !Number.isFinite(length) || length < boxLength / 2 ||
              length > boxLength + tolerance || !(offset >= -tolerance && offset <= 4) || uncountedPaint) return [];
          const start = pixelValue(vertical ? pseudo.top : pseudo.left);
          const end = pixelValue(vertical ? pseudo.bottom : pseudo.right);
          const crossOffset = Number.isFinite(start) ? start : end;
          return crossOffset >= -tolerance && crossOffset + length <= boxLength + tolerance ?
            [{ source, side: side.toLowerCase(), thickness }] : [];
        });
        if (plausibleEdges.length === 1) cues.push(plausibleEdges[0]);
      }
    }
    return cues;
  };
  const measurableEdgePaint = entry => {
    const { element, rect } = entry;
    return !forcedColors && rect.width >= 24 && rect.height >= 12 &&
      measurablePaint(entry) && element.getClientRects().length === 1 && fullyVisibleBox(element, rect);
  };
  const selectionPeer = (element, peer, state) =>
    peer.localName === element.localName && peer.getAttribute("role") === element.getAttribute("role") &&
    peer.getAttribute(state) === "false" && !peer.matches(selectedSelector) &&
    peer.matches(':disabled, [aria-disabled="true"]') === element.matches(':disabled, [aria-disabled="true"]');
  const selectionState = element => {
    if (element.getAttribute("aria-selected") === "true") return "aria-selected";
    if (element.matches(selectedSelector)) return "aria-current";
    if (element.matches('button[aria-pressed="true"], [role~=button][aria-pressed="true"]') &&
        reviewChildren.get(element.parentElement)?.some(({ element: peer }) => selectionPeer(element, peer, "aria-pressed"))) {
      return "aria-pressed";
    }
    return null;
  };
  const inspectAccentEdges = entry => {
    const { element } = entry;
    const state = selectionState(element);
    const kind = state ? "selected" :
      element.matches(alertSelector) ? "alert" : element.matches(cardSelector + ", [data-card]") ? "card" : null;
    if (!kind || !measurableEdgePaint(entry)) return;
    const paint = separationPaint(entry);
    const cues = inspectEdgePaint(entry, kind, paint);
    if (cues.length && accentEdges.length < reviewLimit) accentEdges.push({
      selector: path(element), kind, cues, borderSideCount: paint.borders.length, fillDelta: paint.fillDelta
    });
    return state ? { ...paint, state, cues } : null;
  };
  const inspectSeparation = entry => {
    const { element, css, rect, ancestors } = entry;
    if (forcedColors || element === root || element === document.body || !element.parentElement ||
        !measurablePaint(entry) || rect.width <= 0 || rect.height <= 0) return null;
    const { borders, fillDelta } = separationPaint(entry);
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
  const mobileMetadataReadability = [];
  const metadataTokens = /(?:^|\W)(metadata|meta|timestamp|duration|caption|hint|helper|unit|count|secondary|muted)(?:\W|$)/i;
  const metadataRole = ancestors => {
    for (const node of ancestors.slice(0, 4)) {
      if (node.matches("time")) return "timestamp";
      if (node.matches("figcaption, caption")) return "caption";
      if (node.matches("small")) return "small-print";
      if (node.matches("[data-metadata]")) return "metadata";
      const tokens = (node.getAttribute("class") || "").replace(/([a-z])([A-Z])/g, "$1-$2").replace(/_/g, "-");
      const matched = metadataTokens.exec(tokens)?.[1].toLowerCase();
      if (matched) return matched;
    }
    return null;
  };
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
      if (innerWidth <= 480 && text && !isControl && mobileMetadataReadability.length < reviewLimit &&
          !element.closest("[aria-hidden=true], [inert]") && clippedVisibleBox(element)) {
        const role = metadataRole(ancestors);
        if (role) {
          const fontSize = parseFloat(text.fontSize);
          const leading = parseFloat(text.lineHeight);
          const lineHeight = Number.isFinite(leading) ? leading : null;
          const signals = [];
          if (fontSize < 12) signals.push("compact-font");
          if (lines > 1 && lineHeight !== null && lineHeight < fontSize * 1.2) signals.push("tight-leading");
          if (clippedX || clippedY || ellipsis) signals.push("possible-clipping");
          if (flags.includes("low-text-contrast")) signals.push("low-text-contrast");
          if (signals.length) mobileMetadataReadability.push({
            selector: measurement.selector, role, fontSize, lineHeight, lines,
            contrast: text.contrast, rect: measurement.rect, signals
          });
        }
      }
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
  const fixedSizeContentOverflow = [];
  const clippedComponentNodes = new Map();
  const buttonLabelOverflow = [];
  const reportedButtonLabelBoundaries = new WeakMap();
  const pixelConstraint = (node, axis) => {
    if (!node.computedStyleMap) return null;
    const dimension = axis === "x" ? "width" : "height";
    const sizes = node.computedStyleMap();
    const fixed = sizes.get(dimension);
    const maximum = sizes.get("max-" + dimension);
    const used = parseFloat(style(node)[dimension]);
    if (maximum?.unit === "px" && Math.abs(maximum.value - used) <= geometryThreshold) {
      return { property: "max-" + dimension, pixels: round(maximum.value) };
    }
    if (fixed?.unit === "px" && Math.abs(fixed.value - used) <= geometryThreshold) {
      return { property: dimension, pixels: round(fixed.value) };
    }
    return null;
  };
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
        if (reportedButtonLabelBoundaries.get(element)?.get(node)?.has(axis)) {
          if (clipped) crossing[axis] = true;
          continue;
        }
        crossing[axis] = true;
        const key = path(node) + axis;
        if (!localComponents.has(key) && localComponents.size < reviewLimit) {
          if (clipped) clippedComponentNodes.set(key, node);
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
  const iconToLineHeightMismatch = [];
  const mobileMenuAlignment = [];
  const iconAlignmentControlSelector = buttonSelector + ", a[href], [role~=tab]";
  const labeledControlSelector = iconAlignmentControlSelector + ", [role~=link], [role~=menuitem]";
  const labelGeometry = new Map();
  for (const entry of reviewElements) {
    const { element, ancestors, rect, fragments } = entry;
    const control = ancestors.find(node => node.matches(labeledControlSelector));
    if (!control || incompleteSubtree.has(control)) continue;
    if (!labelGeometry.has(control)) labelGeometry.set(control, { text: [], owners: [], icons: [] });
    const label = labelGeometry.get(control);
    if (element !== control && element.matches(iconSelector) &&
        !ancestors.slice(1, ancestors.indexOf(control)).some(node => node.matches(iconSelector))) {
      label.icons.push(entry);
    }
    if (fragments.length && !ancestors.slice(0, ancestors.indexOf(control)).some(node => node.matches(iconSelector)) &&
        rect.width > 1 && rect.height > 1) {
      label.text.push(...fragments);
      label.owners.push(entry);
    }
  }
  for (const [element, { text, icons }] of labelGeometry) {
    if (iconTextAlignment.length === reviewLimit) break;
    if (!element.matches(iconAlignmentControlSelector) || icons.length !== 1 || !text.length || !oneLine(text)) continue;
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

  const inspectIconProportion = (element, { text, owners, icons }) => {
    if (iconToLineHeightMismatch.length >= reviewLimit || icons.length !== 1 || !text.length || !oneLine(text)) return;
    const control = reviewEntries.get(element);
    const icon = icons[0];
    const label = edgesOf(text);
    if (!control || meaningfulImage(icon) || control.css.writingMode !== "horizontal-tb" ||
        icon.ancestors.some(node => transformed(style(node))) || !clippedVisibleBox(icon.element) ||
        label.right > icon.rect.left + tolerance && icon.rect.right > label.left + tolerance ||
        Math.abs(verticalCenter(icon.rect) - verticalCenter(label)) > Math.max(3, icon.rect.height / 3)) return;
    // Computed "normal" is font-dependent, so only compare resolved line heights.
    const lineHeight = parseFloat(owners[0].css.lineHeight);
    if (!Number.isFinite(lineHeight) || lineHeight <= 0 ||
        owners.some(({ css }) => parseFloat(css.lineHeight) !== lineHeight)) return;
    const ratio = icon.rect.height / lineHeight;
    if (Math.abs(icon.rect.height - lineHeight) < 5 || ratio >= 0.5 && ratio <= 1.5) return;
    iconToLineHeightMismatch.push({
      selector: path(element), iconSelector: path(icon.element),
      iconHeight: round(icon.rect.height), lineHeight: round(lineHeight), ratio: round(ratio)
    });
  };

  const menuNavigationSelector = "nav, [role~=navigation], [role~=menu]";
  const menuItemSelector = "a[href], [role~=link], [role~=menuitem]";
  const mobileMenuGroups = new Map();
  for (const [element, label] of labelGeometry) {
    inspectIconProportion(element, label);
    if (innerWidth > 600 || !element.matches(menuItemSelector)) continue;
    const menu = element.closest(menuNavigationSelector);
    const listItem = element.closest("li, [role~=listitem]");
    const row = listItem && menu?.contains(listItem) ? listItem : element;
    const group = row.parentElement;
    const control = reviewEntries.get(element);
    if (!menu || !group || !menu.contains(group) || incompleteSubtree.has(group) || !control ||
        !label.text.length || !oneLine(label.text) || control.css.writingMode !== "horizontal-tb" ||
        control.ancestors.some(node => transformed(style(node))) || !clippedVisibleBox(element)) continue;
    if (!mobileMenuGroups.has(group)) mobileMenuGroups.set(group, []);
    const box = edgesOf(label.text);
    mobileMenuGroups.get(group).push({
      element, row, box, direction: control.css.direction,
      lead: control.css.direction === "rtl" ? box.right : box.left
    });
  }
  for (const [group, entries] of mobileMenuGroups) {
    if (mobileMenuAlignment.length >= reviewLimit) break;
    if (entries.length < 3 || entries.length > 30 || new Set(entries.map(({ row }) => row)).size !== entries.length ||
        new Set(entries.map(({ direction }) => direction)).size !== 1) continue;
    // Only compare peers in a vertical list. Grids, toolbars, and nested groups have different anchors.
    entries.sort((a, b) => a.box.top - b.box.top);
    if (entries.some(({ box }, i) => i > 0 &&
        (box.top < entries[i - 1].box.bottom - geometryThreshold ||
         box.top - entries[i - 1].box.bottom > 96))) continue;
    const anchor = median(entries.map(({ lead }) => lead));
    const peers = entries.filter(({ lead }) => Math.abs(lead - anchor) <= 4);
    if (peers.length < 2 || peers.length <= entries.length / 2) continue;
    const outliers = entries.filter(({ lead }) => Math.abs(lead - anchor) >= 8);
    if (!outliers.length) continue;
    mobileMenuAlignment.push({
      selector: path(group), anchor: round(anchor), peerCount: peers.length, outlierCount: outliers.length,
      outliers: outliers.slice(0, 5).map(({ element, lead }) => ({
        selector: path(element), offset: round(lead - anchor)
      }))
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


  const truncatedText = [];
  const topHeaderObstruction = [];
  const mapMarkerOverlap = [];
  const cardDimensionOutliers = [];
  const visibleLayoutBox = (box, ancestors, viewport) => {
    const result = intersect(box, viewport);
    for (const node of ancestors) {
      const css = style(node);
      if (node === scrollRoot || node === document.body || css.display === "contents" || css.display === "inline" ||
          css.overflowX === "visible" && css.overflowY === "visible") continue;
      const clip = clientBox(node);
      if (css.overflowX !== "visible") {
        result.left = Math.max(result.left, clip.left);
        result.right = Math.min(result.right, clip.right);
      }
      if (css.overflowY !== "visible") {
        result.top = Math.max(result.top, clip.top);
        result.bottom = Math.min(result.bottom, clip.bottom);
      }
    }
    return result;
  };

  const normalizeLayoutText = value => value?.replace(/\s+/gu, " ").trim();
  const boundedText = (element, inspectedOnly = false) => {
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    const nodes = [];
    let content = "";
    let count = 0;
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (++count > 80 || node.length > 2_000) return null;
      if (inspectedOnly && !reviewEntries.get(node.parentElement)?.fragments.length) continue;
      if (!inspectedOnly && node.parentElement.closest("script, style, template, noscript")) continue;
      content += node.data;
      if (content.length > 2_000) return null;
      if (!whitespace.test(node.data)) nodes.push(node);
    }
    return { nodes, value: normalizeLayoutText(content) };
  };
  const hasFullTextRecovery = (element, ancestors, value) => {
    const title = ancestors.find(node => node.hasAttribute("title"))?.getAttribute("title");
    if (title?.length <= 2_000 && normalizeLayoutText(title) === value) return true;
    const matchesValue = target => target && !target.matches("script, style, template, noscript") &&
      boundedText(target)?.value === value;
    // Evidence of a purpose-built disclosure or tooltip. A generic link or an
    // accessible name alone does not establish that users can reveal the text.
    for (const node of ancestors.slice(0, 3)) {
      if (node.matches("summary") && node.parentElement instanceof HTMLDetailsElement) {
        const children = node.parentElement.children;
        for (let index = 0; index < Math.min(children.length, 12); index++) {
          if (children[index] !== node && matchesValue(children[index])) return true;
        }
      }
      const peers = reviewChildren.get(node.parentElement) || [];
      const triggers = [reviewEntries.get(node), ...peers.slice(0, 12)].filter(Boolean);
      for (const trigger of triggers) {
        if (!activeControl(trigger) && !trigger.element.matches("[tabindex]") && trigger.element !== element) continue;
        for (const attribute of ["aria-describedby", "aria-controls"]) {
          if (attribute === "aria-describedby" && trigger.element !== node) continue;
          const references = trigger.element.getAttribute(attribute);
          if (!references || references.length > 512) continue;
          for (const id of references.trim().split(/\s+/).slice(0, 4)) {
            const target = document.getElementById(id);
            if (target === element || target?.contains(element)) continue;
            if (attribute === "aria-describedby" && !target?.matches("[role~=tooltip]")) continue;
            if (matchesValue(target)) return true;
          }
        }
      }
    }
    return false;
  };
  const inspectButtonLabel = ({ element, css, rect, ancestors }, viewport) => {
    const label = labelGeometry.get(element);
    if (buttonLabelOverflow.length === reviewLimit || !element.matches(buttonSelector) ||
        !label?.text.length || css.writingMode !== "horizontal-tb" ||
        ancestors.some(node => transformed(style(node)) || blockEffects(style(node))) ||
        !overlaps(visibleLayoutBox(rect, ancestors.slice(1), viewport))) return;
    const minimumExcess = Math.max(4, parseFloat(css.fontSize) * 0.2);
    const records = new Map();
    const claimed = [];
    for (const owner of label.owners) {
      const chain = owner.ancestors.slice(0, owner.ancestors.indexOf(element) + 1);
      if (chain.slice(0, -1).some(node => isLayer(style(node)) || transformed(style(node)) ||
          blockEffects(style(node)))) continue;
      const ink = edgesOf(owner.fragments);
      for (const axis of ["x", "y"]) {
        for (const node of chain) {
          const boxStyle = style(node);
          const overflow = axis === "x" ? boxStyle.overflowX : boxStyle.overflowY;
          if (verticalScroller(overflow)) break;
          if ((node !== element && !clipAxes(overflow)) ||
              !node.clientWidth || !node.clientHeight || ["inline", "contents"].includes(boxStyle.display)) continue;
          const box = clientBox(node);
          const excess = axis === "x" ? Math.max(box.left - ink.left, ink.right - box.right) :
            Math.max(box.top - ink.top, ink.bottom - box.bottom);
          if (excess <= minimumExcess) continue;
          if (/\bellipsis\b/.test(boxStyle.textOverflow) || parseInt(boxStyle.webkitLineClamp, 10) > 0) {
            const content = boundedText(node, true);
            if (content?.value && hasFullTextRecovery(node, chain.slice(chain.indexOf(node)).concat(ancestors.slice(1)),
              content.value)) break;
          }
          claimed.push({ owner: owner.element, node, axis });
          if (excess > (records.get(axis)?.excess || 0)) records.set(axis, {
            axis, boundarySelector: path(node), excess, clipped: clipAxes(overflow)
          });
          if (clipAxes(overflow)) break;
        }
      }
    }
    if (!records.size) return;
    for (const { owner, node, axis } of claimed) {
      if (!reportedButtonLabelBoundaries.has(owner)) reportedButtonLabelBoundaries.set(owner, new Map());
      const boundaries = reportedButtonLabelBoundaries.get(owner);
      if (!boundaries.has(node)) boundaries.set(node, new Set());
      boundaries.get(node).add(axis);
    }
    buttonLabelOverflow.push({ selector: path(element), overflow: [...records.values()]
      .map(record => ({ ...record, excess: round(record.excess) })) });
  };

  const decorativeUnderlineMismatch = [];
  const explicitUnderlineSelector = "[data-underline], .underline";
  const underlineAnchorSelector = `h1, h2, h3, h4, h5, h6, [role~=heading], a[href], label,
    ${buttonSelector}, ${explicitUnderlineSelector}`;
  const inspectDecorativeUnderline = ({ element, css, rect, ancestors }, viewport) => {
    if (decorativeUnderlineMismatch.length === reviewLimit || !element.matches(underlineAnchorSelector) ||
        incompleteSubtree.has(element) || css.writingMode !== "horizontal-tb" ||
        element.closest(navigationSelector + ", [role~=tab], [aria-selected=true], [aria-current]:not([aria-current=false])") ||
        ancestors.some(node => transformed(style(node)) || blockEffects(style(node)) ||
          style(node).textDecorationLine.includes("underline"))) return;
    const content = boundedText(element, true);
    if (!content?.value || !/[\p{L}\p{N}]/u.test(content.value)) return;
    const fragments = [];
    for (const node of content.nodes) {
      for (let owner = node.parentElement; owner !== element; owner = owner.parentElement) {
        const ownerStyle = style(owner);
        if (!["inline", "contents"].includes(ownerStyle.display) || isLayer(ownerStyle) ||
            transformed(ownerStyle) || blockEffects(ownerStyle) || ownerStyle.writingMode !== css.writingMode ||
            ownerStyle.textDecorationLine.includes("underline")) return;
      }
      range.selectNodeContents(node);
      for (const box of range.getClientRects()) {
        if (!box.width || !box.height) continue;
        const lineage = reviewEntries.get(node.parentElement).ancestors;
        const visible = visibleLayoutBox(box, lineage, viewport);
        if (visible.right - visible.left < box.width - tolerance || visible.bottom - visible.top < box.height - tolerance) return;
        fragments.push(box);
      }
    }
    if (!fragments.length || !oneLine(fragments)) return;
    const label = edgesOf(fragments);
    const textWidth = label.right - label.left;
    const explicit = element.matches(explicitUnderlineSelector);
    const strips = [];
    const painted = paint => paint.visibility === "visible" && !blockEffects(paint) &&
      (color(paint.backgroundColor)?.[3] > 0 || ["solid", "dotted", "dashed", "double"].includes(paint.borderBottomStyle) &&
        color(paint.borderBottomColor)?.[3] > 0);
    for (const child of reviewChildren.get(element) || []) {
      const marked = child.element.matches(explicitUnderlineSelector);
      if ((!marked && !child.element.matches('[aria-hidden="true"]')) || child.element.childElementCount ||
          child.element.textContent.trim() || !painted(child.css) || transformed(child.css)) continue;
      strips.push({ source: "element", selector: path(child.element), rect: child.rect, explicit: explicit || marked });
    }
    if (css.position !== "static" && css.display !== "inline" && hasGeneratedContent(element)) {
      for (const source of ["::before", "::after"]) {
        const paint = getComputedStyle(element, source);
        if (paint.content !== '""' || paint.display === "none" || paint.position !== "absolute" ||
            !painted(paint) || transformed(paint) || sides.some(side => parseFloat(paint["margin" + side]))) continue;
        const border = side => parseFloat(paint["border" + side + "Width"]) || 0;
        const padding = side => parseFloat(paint["padding" + side]) || 0;
        const extra = (first, last) => paint.boxSizing === "border-box" ? 0 :
          border(first) + border(last) + padding(first) + padding(last);
        const width = parseFloat(paint.width) + extra("Left", "Right");
        const height = parseFloat(paint.height) + extra("Top", "Bottom");
        if (!(width > 0 && height > 0)) continue;
        const host = clientBox(element, rect);
        const left = paint.left !== "auto" ? host.left + parseFloat(paint.left) : host.right - parseFloat(paint.right) - width;
        const top = paint.top !== "auto" ? host.top + parseFloat(paint.top) : host.bottom - parseFloat(paint.bottom) - height;
        if (!Number.isFinite(left) || !Number.isFinite(top)) continue;
        strips.push({ source, rect: { left, top, right: left + width, bottom: top + height }, explicit });
      }
    }
    if (explicit && ["solid", "dotted", "dashed", "double"].includes(css.borderBottomStyle) &&
        color(css.borderBottomColor)?.[3] > 0 && ["Top", "Left", "Right"].every(side => !parseFloat(css[`border${side}Width`]))) {
      strips.push({ source: "border-bottom", rect: { left: rect.left, right: rect.right,
        top: rect.bottom - parseFloat(css.borderBottomWidth), bottom: rect.bottom }, explicit });
    }
    const candidates = strips.filter(({ rect: strip }) => {
      const thickness = strip.bottom - strip.top;
      const width = strip.right - strip.left;
      const distance = strip.top - label.bottom;
      const clip = visibleLayoutBox(strip, ancestors, viewport);
      return thickness > 0 && thickness <= 6 && width >= 12 && textWidth >= 14 &&
        distance >= -3 && distance <= Math.max(6, parseFloat(css.fontSize) * 0.4) &&
        Math.min(Math.abs(strip.left - label.left), Math.abs(strip.right - label.right),
          Math.abs(horizontalCenter(strip) - horizontalCenter(label))) <= 4 &&
        clip.right - clip.left >= width - tolerance && clip.bottom - clip.top >= thickness - tolerance;
    });
    if (candidates.length !== 1) return;
    const [strip] = candidates;
    const underlineWidth = strip.rect.right - strip.rect.left;
    const delta = underlineWidth - textWidth;
    // A short, unmarked rule may be a section accent. Require an explicit
    // underline when a shorter rule could be intentional.
    if (Math.abs(delta) <= Math.max(6, textWidth * 0.15) ||
        (delta < 0 && (!strip.explicit || underlineWidth < textWidth * 0.35))) return;
    decorativeUnderlineMismatch.push({ selector: path(element), source: strip.source,
      ...(strip.selector && { underlineSelector: strip.selector }), textWidth: round(textWidth),
      underlineWidth: round(underlineWidth), delta: round(delta) });
  };
  const inspectTruncatedText = ({ element, css, rect, ancestors }, viewport) => {
    if (truncatedText.length === reviewLimit || incompleteSubtree.has(element) ||
        css.writingMode !== "horizontal-tb") return;
    const ellipsis = /\bellipsis\b/.test(css.textOverflow) && clipAxes(css.overflowX) &&
      /^(block|flow-root|inline-block|list-item|table-cell)$/.test(css.display);
    const clamp = parseInt(css.lineClamp, 10) ||
      (/^(flow-root|inline-block|-webkit-(inline-)?box)$/.test(css.display) && css.webkitBoxOrient === "vertical"
        ? parseInt(css.webkitLineClamp, 10) : 0);
    const excessX = ellipsis ? element.scrollWidth - element.clientWidth : 0;
    const excessY = clamp > 0 && clipAxes(css.overflowY) ? element.scrollHeight - element.clientHeight : 0;
    if (Math.max(excessX, excessY) <= geometryThreshold ||
        ancestors.some(node => transformed(style(node))) ||
        !overlaps(visibleLayoutBox(rect, ancestors.slice(1), viewport))) return;
    const content = boundedText(element, true);
    if (!content?.value) return;
    const boundary = clientBox(element, rect);
    let beyondInlineEdge = false;
    let beyondClamp = false;
    for (const node of content.nodes) {
      const claimed = reportedButtonLabelBoundaries.get(node.parentElement)?.get(element);
      for (let parent = node.parentElement; parent !== element; parent = parent.parentElement) {
        const childStyle = style(parent);
        if (!["inline", "contents"].includes(childStyle.display) || childStyle.position !== "static" ||
            childStyle.writingMode !== css.writingMode || transformed(childStyle)) return;
      }
      range.selectNodeContents(node);
      for (const box of range.getClientRects()) {
        if (!box.width || !box.height) continue;
        beyondInlineEdge ||= !claimed?.has("x") &&
          Math.max(boundary.left - box.left, box.right - boundary.right) > geometryThreshold;
        beyondClamp ||= !claimed?.has("y") && box.top >= boundary.bottom - tolerance &&
          box.bottom > boundary.bottom + geometryThreshold;
      }
    }
    const lineClamped = excessY > geometryThreshold && beyondClamp;
    if ((!lineClamped && !(excessX > geometryThreshold && beyondInlineEdge)) ||
        hasFullTextRecovery(element, ancestors, content.value)) return;
    truncatedText.push({
      selector: path(element), kind: lineClamped ? "line-clamp" : "ellipsis",
      excess: round(lineClamped ? excessY : excessX),
      ...(lineClamped ? { lineLimit: clamp } : {})
    });
  };

  const headerSelector = "header, [role~=banner], " + navigationSelector;
  const topHeaderLayers = new Set();
  const focusTarget = document.activeElement;
  const fragmentTarget = document.querySelector(":target");
  const scrollAncestor = ancestors => ancestors.find(node =>
    node !== document.body && /^(auto|scroll|hidden)$/.test(style(node).overflowY)) || scrollRoot;
  const inspectTopHeader = ({ element, ancestors }, viewport) => {
    if (topHeaderLayers.size === reviewLimit || !element.matches(headerSelector)) return;
    const layerIndex = ancestors.findIndex(node => ["fixed", "sticky"].includes(style(node).position));
    if (layerIndex < 0) return;
    const layer = ancestors[layerIndex];
    const outer = ancestors.slice(layerIndex + 1);
    const layerCss = style(layer);
    const region = layerCss.position === "fixed" ? scrollRoot : scrollAncestor(outer);
    const regionBox = region === scrollRoot ? viewport : clientBox(region);
    const rect = layer.getBoundingClientRect();
    if (topHeaderLayers.has(layer) || [layer, ...outer].some(node => transformed(style(node)) || blockEffects(style(node))) ||
        ![layer, element].some(node => color(style(node).backgroundColor)?.[3] === 1) ||
        Math.abs(rect.top - regionBox.top - (parseFloat(layerCss.top) || 0)) > geometryThreshold ||
        rect.top > regionBox.top + 8 || rect.height > (regionBox.bottom - regionBox.top) / 2 ||
        rect.width < (regionBox.right - regionBox.left) * 0.6) return;
    const band = visibleLayoutBox(rect, outer, viewport);
    if (!overlaps(band)) return;
    topHeaderLayers.add(layer);
    const covered = [];
    let coveredCount = 0;
    let focusedCount = 0;
    for (const subject of reviewElements) {
      const { element: target, rect: targetRect, ancestors: lineage, fragments } = subject;
      const focused = target === focusTarget;
      const atFragment = fragmentTarget && lineage.includes(fragmentTarget);
      const control = activeControl(subject) || focused;
      if (layer.contains(target) || target.contains(layer) ||
          lineage.some(node => ["fixed", "sticky"].includes(style(node).position) || transformed(style(node))) ||
          (!control && (!fragments.length || lineage.slice(1).some(node => {
            const parent = reviewEntries.get(node);
            return parent && activeControl(parent);
          })))) continue;
      const targetRegion = scrollAncestor(lineage.slice(1));
      if ((region !== scrollRoot && targetRegion !== region) ||
          (!focused && !atFragment &&
            (region.scrollTop > geometryThreshold || targetRegion.scrollTop > geometryThreshold))) continue;
      let overlapHeight = 0;
      for (const box of control ? [targetRect] : fragments) {
        const overlap = intersect(visibleLayoutBox(box, control ? lineage.slice(1) : lineage, viewport), band);
        if (!overlaps(overlap)) continue;
        const hit = document.elementFromPoint(horizontalCenter(overlap), verticalCenter(overlap));
        for (let node = hit; node && layer.contains(node); node = node.parentElement) {
          const css = style(node);
          if (color(css.backgroundColor)?.[3] !== 1 || css.backgroundClip !== "border-box" ||
              blockEffects(css)) continue;
          overlapHeight = Math.max(overlapHeight, overlap.bottom - overlap.top);
          break;
        }
      }
      if (!overlapHeight) continue;
      coveredCount++;
      if (focused) focusedCount++;
      // Keep an obscured focused target in the sample, even after three text fragments.
      const sample = { selector: path(target), kind: control ? "control" : "text",
        overlapHeight: round(overlapHeight), focused };
      if (focused) covered.unshift(sample);
      else if (covered.length < 3) covered.push(sample);
    }
    if (coveredCount) topHeaderObstruction.push({
      selector: path(element), layerSelector: path(layer), layerPosition: layerCss.position,
      scrollRegionSelector: region === scrollRoot ? null : path(region), bounds: bounds(rect),
      coveredCount, focusedCount, covered: covered.slice(0, 3)
    });
  };

  const mapSelector = "[data-map], .leaflet-container, .mapboxgl-map, .maplibregl-map, .gm-style";
  const mapMarkerSelector = "[data-map-marker], .map-marker, .leaflet-marker-icon, .mapboxgl-marker, .maplibregl-marker";
  const clusterSelector = "[data-map-cluster], .marker-cluster, .map-marker-cluster";
  const mapMarkers = new Map();
  const collectMapMarker = ({ element, rect, ancestors }, viewport) => {
    if (!element.matches(mapMarkerSelector) || rect.width < 8 || rect.height < 8 || rect.width > 96 || rect.height > 96 ||
        ancestors.some(node => node.matches(clusterSelector + ", [aria-hidden=true]"))) return;
    const map = ancestors.slice(1).find(node => node.matches(mapSelector) ||
      node.matches("[role~=region]") && /\bmap\b/iu.test(node.getAttribute("aria-label")?.slice(0, 100) || ""));
    if (!map || !reviewEntries.has(map) || ancestors.slice(1, ancestors.indexOf(map))
      .some(node => node.matches(mapMarkerSelector))) return;
    const mapRect = reviewEntries.get(map).rect;
    if (mapRect.width < 100 || mapRect.height < 80) return;
    const box = intersect(visibleLayoutBox(rect, ancestors.slice(1), viewport), mapRect);
    if (!overlaps(box)) return;
    if (!mapMarkers.has(map)) mapMarkers.set(map, []);
    const markers = mapMarkers.get(map);
    if (markers.length < 50) markers.push({ element, box });
  };
  const reportMapMarkerOverlap = () => {
    for (const [map, markers] of mapMarkers) {
      for (let index = 0; index < markers.length; index++) {
        const first = markers[index];
        for (const second of markers.slice(index + 1)) {
          if (mapMarkerOverlap.length === reviewLimit) return;
          const overlap = intersect(first.box, second.box);
          if (!overlaps(overlap)) continue;
          const width = overlap.right - overlap.left;
          const height = overlap.bottom - overlap.top;
          const area = box => (box.right - box.left) * (box.bottom - box.top);
          const fraction = width * height / Math.min(area(first.box), area(second.box));
          if (fraction < 0.2) continue;
          mapMarkerOverlap.push({
            selector: path(map), markerSelectors: [path(first.element), path(second.element)],
            overlapWidth: round(width), overlapHeight: round(height), overlapFraction: round(fraction)
          });
        }
      }
    }
  };

  const hasGridSpan = (start, end) =>
    [start, end].some(edge => edge.startsWith("span ") && edge !== "span 1") ||
    start !== "auto" && end !== "auto" && end !== "span 1" && start !== "span 1" &&
      (!/^\d+$/.test(start) || Number(end) - Number(start) !== 1);
  const inspectCardGrid = ({ element, css, ancestors }, viewport) => {
    if (cardDimensionOutliers.length === reviewLimit || !/^(inline-)?grid$/.test(css.display) ||
        css.writingMode !== "horizontal-tb" || incompleteSubtree.has(element) ||
        ancestors.some(node => transformed(style(node)))) return;
    const tracks = css.gridTemplateColumns.replace(/\[[^\]]*\]/g, "").trim().split(/\s+/);
    if (tracks.length < 2 || tracks.length > 12 || tracks.some(track => !/^\d+(?:\.\d+)?px$/.test(track))) return;
    const widths = tracks.map(parseFloat);
    if (Math.min(...widths) < 24 || Math.max(...widths) - Math.min(...widths) > geometryThreshold) return;
    const items = (reviewChildren.get(element) || []).filter(({ css }) => !isLayer(css));
    if (items.length < 3 || items.length > 60 ||
        items.some(({ element }) => !element.matches(cardSelector))) return;
    const cards = items.filter(({ css }) => !transformed(css) &&
      !hasGridSpan(css.gridColumnStart, css.gridColumnEnd) && !hasGridSpan(css.gridRowStart, css.gridRowEnd));
    const rows = [];
    for (const card of [...cards].sort((a, b) => a.rect.top - b.rect.top)) {
      const row = rows[rows.length - 1];
      if (row && Math.abs(card.rect.top - row[0].rect.top) <= geometryThreshold) row.push(card);
      else rows.push([card]);
    }
    const fullRows = rows.filter(row => row.length === tracks.length);
    const fullRowCards = fullRows.flat();
    if (fullRowCards.length < 3) return;
    for (const row of fullRows) {
      const ordered = [...row].sort((a, b) => a.rect.left - b.rect.left);
      if (ordered.some((card, index) => index > 0 && card.rect.left < ordered[index - 1].rect.right - tolerance)) continue;
      for (const card of row) {
        if (cardDimensionOutliers.length === reviewLimit) return;
        const { rect, ancestors } = card;
        if (!overlaps(visibleLayoutBox(rect, ancestors.slice(1), viewport))) continue;
        const comparable = peer => peer !== card && peer.element.localName === card.element.localName;
        const widthPeers = fullRowCards.filter(comparable);
        const heightPeers = row.filter(comparable);
        const estimate = (axis, peers) => {
          if (peers.length < 2) return null;
          const sizes = peers.map(peer => peer.rect[axis]);
          const typical = median(sizes);
          if (Math.max(...sizes) - Math.min(...sizes) > Math.max(4, typical * 0.05) ||
              Math.abs(rect[axis] - typical) <= Math.max(8, typical * 0.12)) return null;
          return round(typical);
        };
        const peerWidth = estimate("width", widthPeers);
        // In two-column rows, a stable height in other full rows can corroborate
        // the matching sibling. Distinct row heights remain valid.
        const heightReference = heightPeers.length === 1 ? widthPeers : heightPeers;
        const peerHeight = heightPeers.length ? estimate("height", heightReference) : null;
        if (peerWidth === null && peerHeight === null) continue;
        cardDimensionOutliers.push({
          selector: path(card.element), gridSelector: path(element), columnCount: tracks.length,
          size: { width: round(rect.width), height: round(rect.height) }, peerWidth, peerHeight
        });
      }
    }
  };

  const viewportBox = { left: 0, top: 0, right: innerWidth, bottom: innerHeight };
  for (const entry of reviewElements) {
    inspectButtonLabel(entry, viewportBox);
  }
  for (const entry of reviewElements) {
    inspectTruncatedText(entry, viewportBox);
    inspectDecorativeUnderline(entry, viewportBox);
    inspectTopHeader(entry, viewportBox);
    collectMapMarker(entry, viewportBox);
    inspectCardGrid(entry, viewportBox);
  }
  reportMapMarkerOverlap();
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

  const fixedCtaObstruction = [];
  const inspectFixedCtas = () => {
    const excluded = `${navigationSelector}, dialog, [role~=dialog], [role~=alertdialog], [popover]`;
    const surfaces = new Map();
    const opaque = ({ css }) => color(css.backgroundColor)?.[3] === 1 && css.backgroundClip === "border-box";
    const rootOverflowY = style(scrollRoot).overflowY;
    const overflowY = rootOverflowY === "visible" && document.body ? style(document.body).overflowY : rootOverflowY;
    const rootMax = clipAxes(overflowY) ? 0 : Math.max(0, scrollRoot.scrollHeight - scrollRoot.clientHeight);
    const lateralPageScroll = scrollRoot.scrollWidth - scrollRoot.clientWidth > geometryThreshold;
    for (const entry of reviewElements) {
      const { element, ancestors } = entry;
      if (!(element === primaryElement || element.matches(buttonSelector + ", a[href], [role~=link]")) ||
          !activeControl(entry) || !clippedVisibleBox(element) ||
          ancestors.some(node => node.matches(excluded + ", [aria-hidden=true]"))) continue;
      const layer = ancestors.find(node => style(node).position === "fixed");
      if (!layer || navLayers.has(layer) || topHeaderLayers.has(layer) ||
          ancestors.some(node => {
            const css = style(node);
            return transformed(css) || blockEffects(css) || /paint|layout|strict|content/.test(css.contain) ||
              css.contentVisibility === "auto" || /transform|filter|perspective|contain/.test(css.willChange);
          })) continue;
      const layerEntry = reviewEntries.get(layer);
      if (!layerEntry || layerEntry.rect.top < innerHeight / 2 || layerEntry.rect.height > innerHeight / 3) continue;
      // A transparent wrapper only contributes the painted button or link.
      const surface = opaque(layerEntry) ? layerEntry : opaque(entry) ? entry : null;
      if (surface && (element === primaryElement || !surfaces.has(surface.element))) {
        surfaces.set(surface.element, { surface, action: element });
      }
    }
    for (const { surface, action } of surfaces.values()) {
      if (fixedCtaObstruction.length === reviewLimit) return;
      const { element, rect, css, ancestors } = surface;
      const band = visibleLayoutBox(rect, ancestors.slice(1), viewportBox);
      if (!overlaps(band)) continue;
      const covered = [];
      for (const entry of reviewElements) {
        const { element: target, rect: targetRect, ancestors: lineage, fragments } = entry;
        const control = activeControl(entry);
        if (element.contains(target) || target.contains(element) || lineage.some(node => {
          const css = style(node);
          return isLayer(css) || transformed(css) || blockEffects(css) || node.matches("[aria-hidden=true], [inert]");
        }) || (!control && (!fragments.length || lineage.slice(1).some(node => node.matches(controlsSelector))))) continue;

        const scrollers = lineage.slice(1).filter(node => isScrollRegion(node, style(node)));
        const region = scrollers[0] || scrollRoot;
        // A single vertical scroll range has a predictable projection. Skip
        // coupled scrollports, lateral scrolling, and intermediate clips.
        if (scrollers.length > 1 || (region !== scrollRoot && rootMax > geometryThreshold) ||
            lateralPageScroll ||
            (region !== scrollRoot && region.scrollWidth - region.clientWidth > geometryThreshold) ||
            lineage.slice(control ? 1 : 0).some(node => node !== scrollRoot && node !== document.body &&
              node !== region && (clipAxes(style(node).overflowY) || clipAxes(style(node).overflowX)))) continue;
        const port = region === scrollRoot ? viewportBox : visibleLayoutBox(clientBox(region),
          reviewEntries.get(region)?.ancestors.slice(1) || [], viewportBox);
        const maxScroll = region === scrollRoot ? rootMax : Math.max(0, region.scrollHeight - region.clientHeight);
        const current = Math.max(0, Math.min(region.scrollTop, maxScroll));
        let overlapHeight = 0;
        let sawCurrent = false;
        for (const box of control ? [targetRect] : fragments) {
          const height = box.bottom - box.top;
          const firstTop = Math.max(port.top, box.top - (maxScroll - current));
          const lastTop = Math.min(port.bottom - height, box.top + current);
          if (height > (port.bottom - port.top) / 2 || firstTop > lastTop + tolerance) continue;
          // A rectangle between two obstructed endpoints has no clear resting
          // position along that scroll axis.
          const measure = top => {
            const overlap = intersect({ left: Math.max(box.left, port.left), right: Math.min(box.right, port.right),
              top, bottom: top + height }, band);
            if (!overlaps(overlap)) return 0;
            const x = horizontalCenter(overlap);
            const y = verticalCenter(overlap);
            const point = { left: x, right: x, top: y, bottom: y };
            return element.contains(document.elementFromPoint(x, y)) &&
              insideSurface(point, rect, cornerProperties.map(property => css[property])) ? overlap.bottom - overlap.top : 0;
          };
          const minimum = Math.min(measure(firstTop), measure(lastTop));
          if (!minimum) continue;
          overlapHeight = Math.max(overlapHeight, minimum);
          sawCurrent ||= !!measure(box.top);
        }
        if (overlapHeight) covered.push({ selector: path(target), kind: control ? "control" : "text",
          minimumOverlapHeight: round(overlapHeight), currentlyCovered: sawCurrent,
          scrollRegionSelector: region === scrollRoot ? null : path(region) });
      }
      if (covered.length) fixedCtaObstruction.push({ selector: path(action), surfaceSelector: path(element),
        bounds: bounds(rect), coveredCount: covered.length, covered: covered.slice(0, 3) });
    }
  };

  const tabPanelMismatches = [];
  const impossibleCalendarDates = [];
  const ids = value => value?.trim().split(/\s+/).filter(Boolean) || [];
  const uniqueElement = id => {
    const matches = document.querySelectorAll("#" + CSS.escape(id));
    return matches.length === 1 ? matches[0] : null;
  };
  const semanticResult = (results, element, reason) => {
    if (results.length < reviewLimit) results.push({ selector: path(element), ...unverified(reason) });
  };
  const carouselSelector = '[aria-roledescription="carousel" i]';
  const slideSelector = '[aria-roledescription="slide" i], [role~=tabpanel]';
  const slideIndicatorSelector = 'button[aria-controls], [role~=button][aria-controls], [role~=tab][aria-controls]';
  const carouselIndicatorMismatch = [];
  const inspectCarouselIndicators = carousel => {
    if (carouselIndicatorMismatch.length === reviewLimit || !clippedVisibleBox(carousel)) return;
    const unsure = reason => semanticResult(carouselIndicatorMismatch, carousel, reason);
    if (incompleteSubtree.has(carousel)) return unsure("incomplete-carousel-scope");
    const own = selector => [...carousel.querySelectorAll(selector)].filter(element => element.closest(carouselSelector) === carousel);
    const slides = own(slideSelector);
    if (slides.length < 2) return unsure("carousel-slides-unresolved");
    const indicators = new Map();
    for (const indicator of own(slideIndicatorSelector)) {
      const targets = ids(indicator.getAttribute("aria-controls"));
      if (targets.length !== 1 || !clippedVisibleBox(indicator)) continue;
      const target = uniqueElement(targets[0]);
      if (!slides.includes(target)) continue;
      if (indicators.has(target)) return unsure("carousel-indicators-ambiguous");
      indicators.set(target, indicator);
    }
    if (indicators.size !== slides.length) return unsure("carousel-indicators-unresolved");
    const current = [...indicators.entries()].filter(([, indicator]) => indicator.matches(selectedSelector));
    if (current.length !== 1) return unsure("carousel-selection-unresolved");

    // A partially visible next slide is normal. Near-ties can occur mid-swipe or in a multi-item view.
    const samples = slides.map(slide => {
      const box = clippedVisibleBox(slide);
      const fraction = box ? (box.width * box.height) / (box.rect.width * box.rect.height) : 0;
      return { slide, box, fraction };
    }).sort((first, second) => second.fraction - first.fraction);
    const [leading, next] = samples;
    if (leading.fraction < 0.6 || leading.fraction - next.fraction < 0.2) {
      return unsure("dominant-slide-unresolved");
    }
    const { left, top, width, height } = leading.box;
    const samplesOnSlide = [[0.5, 0.5], [0.25, 0.25], [0.75, 0.25], [0.25, 0.75], [0.75, 0.75]]
      .filter(([x, y]) => leading.slide.contains(document.elementFromPoint(left + width * x, top + height * y)));
    if (samplesOnSlide.length < 3) return unsure("dominant-slide-obscured");
    const [[indicated, indicator]] = current;
    if (indicated === leading.slide) return;
    carouselIndicatorMismatch.push({
      status: "mismatch",
      selector: path(carousel),
      indicatorSelector: path(indicator),
      indicatedSlideSelector: path(indicated),
      visibleSlideSelector: path(leading.slide),
      visibleFraction: round(leading.fraction),
      runnerUpFraction: round(next.fraction)
    });
  };
  const semanticVisibility = element => {
    if (hiddenByDisclosure(element)) return "hidden";
    for (let node = element; node; node = node.parentElement) {
      const css = style(node);
      if (css.display === "none" || Number(css.opacity) === 0 || css.contentVisibility === "hidden") return "hidden";
    }
    const visibility = style(element).visibility;
    if (visibility === "hidden" || visibility === "collapse") {
      const descendants = [...element.querySelectorAll("*")];
      return descendants.every(node => seen.has(node) && !reviewEntries.has(node)) ? "hidden" : "unknown";
    }
    // A box may be absent or displaced without the author hiding its contents.
    const entry = reviewEntries.get(element);
    if (!entry || !overlaps(intersect(entry.rect, viewportBox)) ||
        entry.ancestors.some(node => {
          const css = style(node);
          if (transformed(css) || css.clipPath !== "none" || (css.maskImage && css.maskImage !== "none")) return true;
          if (node === element || node === scrollRoot || node === document.body || css.display === "contents" ||
              (css.overflowX === "visible" && css.overflowY === "visible")) return false;
          const box = intersect(entry.rect, clientBox(node));
          return (css.overflowX !== "visible" && box.left >= box.right) ||
            (css.overflowY !== "visible" && box.top >= box.bottom);
        })) return "unknown";
    return "visible";
  };
  const tablistSelector = '[role~="tablist"]';
  const tabSelector = '[role~="tab"]';
  const panelSelector = '[role~="tabpanel"]';
  let panelsByLabel;
  const panelsForTab = tab => {
    const targets = ids(tab.getAttribute("aria-controls"));
    if (targets.length) return targets.map(uniqueElement);
    if (!tab.id || uniqueElement(tab.id) !== tab) return [];
    if (!panelsByLabel) {
      panelsByLabel = new Map();
      for (const panel of document.querySelectorAll(panelSelector + "[aria-labelledby]")) {
        for (const id of new Set(ids(panel.getAttribute("aria-labelledby")))) {
          if (!panelsByLabel.has(id)) panelsByLabel.set(id, []);
          panelsByLabel.get(id).push(panel);
        }
      }
    }
    return panelsByLabel.get(tab.id) || [];
  };
  const inspectTabPanels = tablist => {
    if (tabPanelMismatches.length === reviewLimit || semanticVisibility(tablist) !== "visible") return;
    const unsure = reason => semanticResult(tabPanelMismatches, tablist, reason);
    if (incompleteSubtree.has(tablist)) return unsure("incomplete-tablist-scope");
    const tabs = [...tablist.querySelectorAll(tabSelector)].filter(tab => tab.closest(tablistSelector) === tablist);
    if (tablist.hasAttribute("aria-owns") || tabs.length < 2) return unsure("tab-ownership-unresolved");
    const selected = tabs.filter(tab => tab.getAttribute("aria-selected") === "true");
    if (selected.length !== 1 || semanticVisibility(selected[0]) !== "visible") {
      return unsure("selected-tab-unresolved");
    }
    const groups = tabs.map(panelsForTab);
    if (groups.some(group => group.length !== 1 || !group[0]?.matches(panelSelector) || !seen.has(group[0]))) {
      return unsure("linked-panels-unresolved");
    }
    const panels = groups.map(([panel]) => panel);
    if (new Set(panels).size !== tabs.length) return unsure("panel-ownership-ambiguous");
    const visibility = panels.map(semanticVisibility);
    const visibleCount = visibility.filter(value => value === "visible").length;
    if (visibleCount !== 1 || visibility.includes("unknown")) return unsure("displayed-panel-unresolved");
    const expected = tabs.indexOf(selected[0]);
    const displayed = visibility.indexOf("visible");
    if (expected === displayed) return;
    tabPanelMismatches.push({
      status: "mismatch", selector: path(tablist), selectedTabSelector: path(tabs[expected]),
      expectedPanelSelector: path(panels[expected]), displayedTabSelector: path(tabs[displayed]),
      displayedPanelSelector: path(panels[displayed])
    });
  };

  const monthNames = "january february march april may june july august september october november december".split(" ");
  const monthPattern = "(" + monthNames.map(name => name === "may" ? name : name.slice(0, 3) + "(?:" + name.slice(3) + "|\\.)?")
    .join("|") + ")";
  const monthYear = new RegExp("^(?:(?:calendar|date picker)(?: for)? )?" + monthPattern + ",? +([0-9]{4})$", "i");
  const englishDate = new RegExp("^(?:(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday),? )?" +
    "(?:" + monthPattern + " +([0-9]{1,2})|([0-9]{1,2}) +" + monthPattern + "),? +([0-9]{4})$", "i");
  const calendarSelector = 'table:not([role]), [role~="grid"], [role~="table"]';
  const dayCellSelector = 'td:not([role]), [role~="gridcell"], [role~="cell"]';
  const calendarLabel = /^(?:calendar|date picker)\b/i;
  const weekdays = "sunday monday tuesday wednesday thursday friday saturday".split(" ");
  const tidyDateText = text => text?.trim().replace(/\s+/g, " ") || "";
  const weekdayNumber = text => {
    const name = tidyDateText(text).toLowerCase().replace(/\.$/, "");
    return name.length >= 2 ? weekdays.findIndex(day => day.startsWith(name)) : -1;
  };
  const calendarHeaderVisibility = [];
  const weekdayHeaderSelector = 'th:not([scope=row]), [role~="columnheader"]';
  const weekdayHeaderContent = element => {
    const text = tidyDateText(element.innerText);
    if (!text || text.length > 12) return null;
    const named = weekdayNumber(element.getAttribute("aria-label"));
    const full = weekdayNumber(text);
    if (named >= 0 || full >= 0) return named >= 0 ? named : full;
    return /^[smtwf]$/i.test(text) ? text.toLowerCase() : null;
  };
  const isWeekdayHeaderRow = headers => {
    if (headers.length !== 7) return false;
    const names = headers.map(weekdayHeaderContent);
    return weekdays.some((_, start) => names.every((name, index) => {
      const day = (start + index) % 7;
      return name === day || name === weekdays[day][0];
    }));
  };
  const weekdayHeaderGroups = new Map();
  for (const { element } of reviewElements) {
    if (!element.matches(weekdayHeaderSelector) || !element.parentElement) continue;
    const row = element.parentElement;
    if (!weekdayHeaderGroups.has(row)) weekdayHeaderGroups.set(row, []);
    weekdayHeaderGroups.get(row).push(element);
  }
  const weekdayRows = [...weekdayHeaderGroups.entries()].filter(([, headers]) => isWeekdayHeaderRow(headers));
  const visibleWeekdayCount = headers => headers.filter(header => {
    const text = boundedText(header, true);
    return text?.nodes.some(node => {
      range.selectNodeContents(node);
      return [...range.getClientRects()].some(fragment => {
        if (!fragment.width || !fragment.height) return false;
        const { ancestors } = reviewEntries.get(node.parentElement);
        const box = visibleLayoutBox(fragment, ancestors, viewportBox);
        return box.right - box.left >= fragment.width * 0.65 && box.bottom - box.top >= fragment.height * 0.65;
      });
    });
  }).length;

  const inspectCalendarHeaders = (calendar, cells) => {
    if (calendarHeaderVisibility.length >= reviewLimit || incompleteSubtree.has(calendar)) return;
    const entry = reviewEntries.get(calendar);
    const scroller = entry.ancestors.find(node => isScrollRegion(node, style(node)));
    if (!scroller || scroller.scrollTop < 8 ||
        entry.ancestors.some(node => transformed(style(node)))) return;
    const local = weekdayRows.filter(([row]) => row.closest(calendarSelector) === calendar);
    if (!local.length) return;
    const visibleDays = cells.map(cell => reviewEntries.get(cell)).filter(({ rect, ancestors }) => {
      const box = visibleLayoutBox(rect, ancestors.slice(1), viewportBox);
      return box.right - box.left >= rect.width * 0.7 && box.bottom - box.top >= rect.height * 0.7;
    });
    if (visibleDays.length < 7) return;
    // A separate header row can provide context when it lines up with these date columns.
    const localHeaders = local[0][1];
    const aligned = ([, headers]) => headers.every((header, index) => {
      const other = reviewEntries.get(header).rect;
      const reference = reviewEntries.get(localHeaders[index]).rect;
      return Math.abs(horizontalCenter(other) - horizontalCenter(reference)) <= Math.max(3, reference.width * 0.15);
    });
    const closestViewport = clientBox(scroller);
    const shared = weekdayRows.filter(([row]) => row.closest(calendarSelector) !== calendar &&
      (scroller.contains(row) || scroller.parentElement?.contains(row)) &&
      reviewEntries.get(row)?.rect.top <= closestViewport.top + 36).filter(aligned);
    const visible = Math.max(...[...local, ...shared].map(([, headers]) => visibleWeekdayCount(headers)));
    if (visible === 7) return;
    calendarHeaderVisibility.push({
      selector: path(calendar), scrollRegionSelector: path(scroller), headerSelector: path(local[0][0]),
      visibleWeekdayCount: visible, expectedWeekdayCount: 7, visibleDayCount: visibleDays.length,
      scrollTop: round(scroller.scrollTop)
    });
  };
  const monthNumber = name => monthNames.findIndex(month => month.startsWith(name.slice(0, 3).toLowerCase())) + 1;
  const maxDay = (year, month) => {
    const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    return [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1];
  };
  const cellDate = (cell, day) => {
    const labels = [cell, ...cell.querySelectorAll("button[aria-label], [role~=button][aria-label], time[datetime]")];
    const dates = new Map();
    for (const label of labels) {
      if (label !== cell && !reviewEntries.has(label)) continue;
      const english = englishDate.exec(tidyDateText(label.getAttribute("aria-label")));
      const iso = /^([0-9]{4})-([0-9]{2})-([0-9]{2})$/.exec(label.getAttribute("datetime") || "");
      for (const date of [english && {
        year: +english[5], month: monthNumber(english[1] || english[4]), day: +(english[2] || english[3])
      }, iso && { year: +iso[1], month: +iso[2], day: +iso[3] }]) {
        if (date) dates.set(JSON.stringify(date), date);
      }
    }
    if (!dates.size) return undefined;
    const [date] = dates.values();
    return dates.size === 1 && date.year > 0 && date.month >= 1 && date.month <= 12 && date.day === day ? date : null;
  };
  const inspectCalendar = calendar => {
    if (impossibleCalendarDates.length === reviewLimit) return;
    const label = tidyDateText(calendar.getAttribute("aria-label"));
    const references = ids(calendar.getAttribute("aria-labelledby"));
    const heading = calendar.previousElementSibling;
    const caption = calendar.querySelector(":scope > caption");
    const labelNodes = references.length ? references.map(uniqueElement) : [caption, heading?.matches(
      'h1, h2, h3, h4, h5, h6, [role~="heading"]') ? heading : null];
    const labels = [label, ...labelNodes.filter(node => node && reviewEntries.has(node) &&
      !incompleteSubtree.has(node)).map(node => tidyDateText(node.innerText))];
    const months = labels.map(value => monthYear.exec(value)).filter(Boolean);
    const namedCalendar = labels.some(value => calendarLabel.test(value));
    if (!months.length && !namedCalendar) return;
    const headers = [...calendar.querySelectorAll('th, [role~="columnheader"]')].filter(cell =>
      cell.closest(calendarSelector) === calendar && reviewEntries.has(cell));
    const weekdayHeaders = new Set(headers.flatMap(cell => [
      weekdayNumber(cell.getAttribute("aria-label")), weekdayNumber(cell.innerText)
    ]).filter(value => value >= 0));
    const unsure = reason => semanticResult(impossibleCalendarDates, calendar, reason);
    const cells = [...calendar.querySelectorAll(dayCellSelector)].filter(cell =>
      cell.closest(calendarSelector) === calendar && reviewEntries.has(cell));
    const days = [];
    let ambiguous = false;
    for (const cell of cells) {
      const content = tidyDateText(cell.innerText);
      if (!content) continue;
      if (!/^[0-9]{1,2}$/.test(content)) {
        ambiguous = true;
        continue;
      }
      const day = +content;
      const date = cellDate(cell, day);
      if (date === null) ambiguous = true;
      days.push({ cell, day, date });
    }
    const language = calendar.closest("[lang]")?.getAttribute("lang").trim();
    if (!language || /^en(?:-|$)/i.test(language)) inspectCalendarHeaders(calendar, cells);
    if (!namedCalendar && weekdayHeaders.size !== 7 && !days.some(entry => entry.date)) return;
    if (language && !/^en(?:-|$)/i.test(language)) return unsure("unsupported-calendar-language");
    if (incompleteSubtree.has(calendar)) return unsure("incomplete-calendar-scope");
    if (!months.length) return unsure("calendar-month-year-unresolved");
    const [, monthName, yearString] = months[0];
    const year = +yearString;
    const month = monthNumber(monthName);
    if (!year || months.some(([, name, otherYear]) => +otherYear !== year || monthNumber(name) !== month)) {
      return unsure("calendar-month-year-unresolved");
    }
    const report = ({ cell, day }, date, evidence) => {
      const daysInMonth = maxDay(date.year, date.month);
      if ((day < 1 || day > daysInMonth) && impossibleCalendarDates.length < reviewLimit) {
        impossibleCalendarDates.push({ status: "impossible", selector: path(calendar), cellSelector: path(cell),
          year: date.year, month: date.month, day, daysInMonth, evidence });
      }
    };
    for (const entry of days) if (entry.date) report(entry, entry.date, "explicit-date");
    if (days.length && days.every(entry => entry.date)) return;

    // Infer assignment only when the day cells form a contiguous month sequence.
    // A partial leading week can belong to the previous month. The next 1 starts a new month.
    const first = days.findIndex(({ day }) => day === 1);
    if (ambiguous || first < 0 || first > 6) return unsure("calendar-day-month-unresolved");
    const rollover = days.findIndex(({ day }, index) => index > first && day === 1);
    const current = days.slice(first, rollover === -1 ? undefined : rollover);
    const leading = days.slice(0, first);
    const trailing = rollover === -1 ? [] : days.slice(rollover);
    const previous = month === 1 ? { year: year - 1, month: 12 } : { year, month: month - 1 };
    const next = month === 12 ? { year: year + 1, month: 1 } : { year, month: month + 1 };
    const supportsMonth = (entry, date) => entry.date === undefined ||
      (entry.date?.year === date.year && entry.date?.month === date.month);
    const sequence = (entries, date, start) => entries.every((entry, index) =>
      entry.day === start + index && supportsMonth(entry, date));
    const currentDate = { year, month };
    if (current.length < maxDay(year, month) || trailing.length > 14 ||
        (leading.length && (!previous.year || leading[0].day < 22 || !sequence(leading, previous, leading[0].day))) ||
        !sequence(current, currentDate, 1) || !sequence(trailing, next, 1)) {
      return unsure("calendar-day-month-unresolved");
    }
    for (const [entries, date] of [[leading, previous], [current, currentDate]]) {
      for (const entry of entries) if (!entry.date) report(entry, date, "day-sequence");
    }
  };
  for (const { element } of reviewElements) {
    if (element.matches(carouselSelector)) inspectCarouselIndicators(element);
    if (element.matches(tablistSelector)) inspectTabPanels(element);
    if (element.matches(calendarSelector)) inspectCalendar(element);
  }

  const floatingLabelOverlap = [];
  const rowActionOverflow = [];
  const expandedMenuObstruction = [];
  let textMetrics;

  // Native text controls do not expose text range geometry. Estimate the ink
  // bounds for horizontal, single-line text where the entire value fits.
  const inputInk = ({ element, css, rect, ancestors }) => {
    if (css.writingMode !== "horizontal-tb" || css.textTransform !== "none" ||
        css.textShadow !== "none" || ancestors.some(node => transformed(style(node)))) return null;
    const value = element.value;
    if (!value || value.length > 500 || whitespace.test(value) || /[\p{Bidi_Control}\p{Script=Hebrew}\p{Script=Arabic}]/u.test(value)) {
      return null;
    }
    textMetrics ||= document.createElement("canvas").getContext("2d");
    if (!textMetrics) return null;
    textMetrics.font = [css.fontStyle, css.fontWeight, css.fontSize, css.fontFamily].join(" ");
    textMetrics.direction = css.direction;
    textMetrics.textAlign = "left";
    textMetrics.letterSpacing = css.letterSpacing === "normal" ? "0px" : css.letterSpacing;
    textMetrics.wordSpacing = css.wordSpacing === "normal" ? "0px" : css.wordSpacing;
    const ink = textMetrics.measureText(value);
    const pixel = property => parseFloat(css[property]) || 0;
    const inner = {
      left: rect.left + pixel("borderLeftWidth") + pixel("paddingLeft"),
      right: rect.right - pixel("borderRightWidth") - pixel("paddingRight"),
      top: rect.top + pixel("borderTopWidth") + pixel("paddingTop"),
      bottom: rect.bottom - pixel("borderBottomWidth") - pixel("paddingBottom")
    };
    const remaining = inner.right - inner.left - ink.width;
    const indent = pixel("textIndent");
    if (remaining < Math.abs(indent) || element.scrollLeft || css.textIndent.endsWith("%")) return null;
    const rtl = css.direction === "rtl";
    const align = css.textAlign;
    const alignRight = align === "right" || (align === "end" && !rtl) || (align === "start" && rtl);
    const alignCenter = align === "center" || align === "-webkit-center";
    const origin = inner.left + (alignCenter ? remaining / 2 : alignRight ? remaining : 0) + (rtl ? -indent : indent);
    const baseline = verticalCenter(inner) + (ink.fontBoundingBoxAscent - ink.fontBoundingBoxDescent) / 2;
    return intersect(inner, {
      left: origin - ink.actualBoundingBoxLeft, right: origin + ink.actualBoundingBoxRight,
      top: baseline - ink.actualBoundingBoxAscent, bottom: baseline + ink.actualBoundingBoxDescent
    });
  };
  const inspectFloatingLabel = entry => {
    const { element, ancestors } = entry;
    if (floatingLabelOverlap.length >= reviewLimit || !(element instanceof HTMLInputElement) ||
        !["text", "email", "tel", "url"].includes(element.type) || !element.labels?.length) return;
    const ink = inputInk(entry);
    if (!ink) return;
    const valueBox = visibleLayoutBox(ink, ancestors.slice(1), viewportBox);
    if (!overlaps(valueBox)) return;
    for (const label of [...element.labels].slice(0, 5)) {
      if (floatingLabelOverlap.length >= reviewLimit || !reviewEntries.has(label)) continue;
      const text = boundedText(label, true);
      if (!text) continue;
      let intersection;
      for (const node of text.nodes) {
        const { ancestors: labelAncestors } = reviewEntries.get(node.parentElement);
        range.selectNodeContents(node);
        for (const fragment of range.getClientRects()) {
          const overlap = intersect(valueBox, visibleLayoutBox(fragment, labelAncestors, viewportBox));
          if (overlaps(overlap) && (!intersection || overlap.right - overlap.left > intersection.right - intersection.left)) {
            intersection = overlap;
          }
        }
      }
      if (intersection) {
        floatingLabelOverlap.push({
          selector: path(element), labelSelector: path(label),
          overlapWidth: round(intersection.right - intersection.left),
          overlapHeight: round(intersection.bottom - intersection.top)
        });
      }
    }
  };

  const actionRowSelector = "li, [role~=listitem], article, [role~=article], tr, [role~=row]";
  const menuSelector = "[role~=menu]";
  const inspectRowAction = ({ element, rect, ancestors }) => {
    if (rowActionOverflow.length >= reviewLimit || !element.matches(buttonSelector)) return;
    const row = element.closest(actionRowSelector);
    const rowEntry = row && reviewEntries.get(row);
    if (!rowEntry || row === element || row.closest(navigationSelector + ", [role~=menubar], " + menuSelector)) return;
    const actionLineage = ancestors.slice(0, ancestors.indexOf(row) + 1);
    if (actionLineage.some(node => {
      const css = style(node);
      return css.position === "fixed" || transformed(css) || activeMenus.has(node) ||
        node.matches(menuSelector + ", [popover], [role~=listbox], [role~=dialog]") || /^(auto|scroll)$/.test(css.overflowX) && node.scrollWidth > node.clientWidth + geometryThreshold;
    })) return;
    const visibleRow = visibleLayoutBox(rowEntry.rect, rowEntry.ancestors.slice(1), viewportBox);
    if (!overlaps(visibleRow) || rect.bottom <= visibleRow.top || rect.top >= visibleRow.bottom) return;
    const left = Math.max(0, rowEntry.rect.left - rect.left);
    const right = Math.max(0, rect.right - rowEntry.rect.right);
    if (Math.max(left, right) > geometryThreshold) {
      rowActionOverflow.push({
        selector: path(row), actionSelector: path(element), outsideLeft: round(left), outsideRight: round(right)
      });
    }
  };

  const activeMenus = new Set();
  const popupActionSelector = buttonSelector + ", a[href], [role~=menuitem], [role~=menuitemcheckbox], [role~=menuitemradio]";
  for (const { element } of reviewElements) {
    if (element.matches(menuSelector) && !element.closest("[aria-hidden=true]")) activeMenus.add(element);
    if (!element.matches("[aria-expanded=true][aria-controls]")) continue;
    for (const id of ids(element.getAttribute("aria-controls")).slice(0, 4)) {
      const popup = uniqueElement(id);
      const popupEntry = popup && reviewEntries.get(popup);
      if (popupEntry && (popup.matches(menuSelector + ", :popover-open") || isLayer(popupEntry.css))) activeMenus.add(popup);
    }
  }
  const containingMenu = element => {
    for (let node = element.parentElement; node; node = node.parentElement) {
      if (activeMenus.has(node)) return node;
    }
    return null;
  };
  const samplePoints = [[0.5, 0.5], [0.2, 0.2], [0.8, 0.2], [0.2, 0.8], [0.8, 0.8]];
  const inspectExpandedMenu = ({ element, rect, ancestors }) => {
    if (!activeMenus.size || expandedMenuObstruction.length >= reviewLimit ||
        !element.matches(popupActionSelector) || element.closest("[inert]") || style(element).pointerEvents === "none") return;
    const menu = containingMenu(element);
    if (!menu || activeMenus.has(element)) return;
    const visibleItem = visibleLayoutBox(rect, ancestors.slice(1), viewportBox);
    if (!overlaps(visibleItem)) return;
    const blockers = new Map();
    for (const [fromLeft, fromTop] of samplePoints) {
      const x = visibleItem.left + fromLeft * (visibleItem.right - visibleItem.left);
      const y = visibleItem.top + fromTop * (visibleItem.bottom - visibleItem.top);
      const [first, ...behind] = document.elementsFromPoint(x, y);
      if (!first || menu.contains(first) || first.contains(menu) ||
          !behind.some(node => element.contains(node))) continue;
      blockers.set(first, (blockers.get(first) || 0) + 1);
    }
    if (blockers.size) {
      expandedMenuObstruction.push({
        selector: path(menu), actionSelector: path(element),
        sampleCount: samplePoints.length,
        blockedCount: [...blockers.values()].reduce((sum, count) => sum + count, 0),
        blockerSelectors: [...blockers.keys()].map(path)
      });
    }
  };

  const shadowDensity = [];
  const visibleShadows = new Map();
  const svgIconOccupancy = [];
  const inspectShadowDensity = ({ element, css, ancestors }) => {
    if (forcedColors || element.matches(":focus-within") ||
        element.closest(paintStates) || ancestors.some(node => blockEffects(style(node)))) return;
    const box = clippedVisibleBox(element);
    if (!box || box.width < 16 || box.height < 12 ||
        box.width * box.height < box.rect.width * box.rect.height / 2) return;
    if (css.boxShadow === "none") return;
    const layers = shadowLayers(css.boxShadow).filter(({ rgba, inset, x, y, blur, spread }) =>
      !inset && rgba[3] >= 0.08 && Math.max(Math.abs(x), Math.abs(y), blur, spread) >= 1);
    visibleShadows.set(element, layers);
    if (layers.length >= 3 && shadowDensity.length < reviewLimit) {
      shadowDensity.push({ selector: path(element), kind: "stacked", layerCount: layers.length, layers });
    }
  };
  const inspectRepeatedShadows = (parent, children) => {
    if (shadowDensity.length >= reviewLimit || children.length < 3 || children.length > 48 ||
        reviewedChildCounts.get(parent) !== parent.childElementCount) return;
    const groups = new Map();
    for (const { element, css } of children) {
      const layers = visibleShadows.get(element);
      if (!layers?.length) continue;
      const key = JSON.stringify([element.localName, element.getAttribute("role"), css.position, layers]);
      if (!groups.has(key)) groups.set(key, { layers, members: [] });
      groups.get(key).members.push(element);
    }
    for (const { layers, members } of groups.values()) {
      if (shadowDensity.length >= reviewLimit) break;
      if (members.length < 3) continue;
      const peers = children.filter(({ element, css }) => element.localName === members[0].localName &&
        element.getAttribute("role") === members[0].getAttribute("role") &&
        css.position === style(members[0]).position && clippedVisibleBox(element));
      if (members.length / peers.length < 0.6) continue;
      shadowDensity.push({
        selector: path(parent), kind: "repeated", count: members.length, peerCount: peers.length,
        layerCount: layers.length, layers, sampleSelectors: members.slice(0, 3).map(path)
      });
    }
  };

  const svgGeometryTags = new Set(["path", "rect", "circle", "ellipse", "line", "polyline", "polygon"]);
  function svgInkBox(svg) {
    let left = Infinity;
    let top = Infinity;
    let right = -Infinity;
    let bottom = -Infinity;
    let total = 0;
    const tree = document.createTreeWalker(svg, NodeFilter.SHOW_ELEMENT);
    for (let shape = tree.nextNode(); shape; shape = tree.nextNode()) {
      if (++total > 48) return null;
      if (shape.matches("title, desc, g")) {
        if (shape.matches("g") && blockEffects(style(shape))) return null;
        continue;
      }
      if (!svgGeometryTags.has(shape.localName)) return null;
      const css = style(shape);
      if (!shape.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) continue;
      if (blockEffects(css) || css.vectorEffect !== "none" || css.markerStart !== "none" ||
          css.markerMid !== "none" || css.markerEnd !== "none" || css.fill.startsWith("url(") ||
          css.stroke.startsWith("url(")) return null;
      const painted = value => value !== "none" && (color(value)?.[3] ?? 1) > 0;
      const fill = shape.localName !== "line" && painted(css.fill) && Number(css.fillOpacity) > 0;
      const stroke = painted(css.stroke) && Number(css.strokeOpacity) > 0 ? parseFloat(css.strokeWidth) : 0;
      if (!Number.isFinite(stroke) || (stroke && !/px$/.test(css.strokeWidth))) return null;
      if (!fill && !stroke) continue;
      const matrix = shape.getScreenCTM();
      if (!matrix) return null;
      const { x, y, width, height } = shape.getBBox();
      if (!stroke && (!width || !height)) continue;
      const strokeX = stroke / 2 * Math.hypot(matrix.a, matrix.c);
      const strokeY = stroke / 2 * Math.hypot(matrix.b, matrix.d);
      for (const point of [new DOMPoint(x, y), new DOMPoint(x + width, y),
        new DOMPoint(x, y + height), new DOMPoint(x + width, y + height)]) {
        const projected = point.matrixTransform(matrix);
        left = Math.min(left, projected.x - strokeX);
        top = Math.min(top, projected.y - strokeY);
        right = Math.max(right, projected.x + strokeX);
        bottom = Math.max(bottom, projected.y + strokeY);
      }
    }
    return right > left && bottom > top ? { left, top, right, bottom } : null;
  }

  const inspectSvgIcon = ({ element, css, ancestors }) => {
    if (svgIconOccupancy.length >= reviewLimit || forcedColors || !(element instanceof SVGSVGElement) ||
        element.ownerSVGElement ||
        !element.closest(buttonSelector + ", a[href], [role~=link]") ||
        ancestors.some(node => blockEffects(style(node)) || transformed(style(node))) ||
        sides.some(side => parseFloat(css["border" + side + "Width"]) || parseFloat(css["padding" + side]))) return;
    const box = clippedVisibleBox(element);
    if (!box || box.width < 12 || box.height < 12 || box.width > 48 || box.height > 48 ||
        box.width !== box.rect.width || box.height !== box.rect.height) return;
    const ink = svgInkBox(element);
    if (!ink) return;
    const left = Math.max(ink.left, box.rect.left);
    const top = Math.max(ink.top, box.rect.top);
    const right = Math.min(ink.right, box.rect.right);
    const bottom = Math.min(ink.bottom, box.rect.bottom);
    if (left >= right || top >= bottom) return;
    const x = (right - left) / box.width;
    const y = (bottom - top) / box.height;
    const offsetX = (left + right) / 2 - (box.rect.left + box.width / 2);
    const offsetY = (top + bottom) / 2 - (box.rect.top + box.height / 2);
    const small = Math.max(x, y) < 0.65;
    const offCenter = Math.abs(offsetX) > 0.12 * box.width || Math.abs(offsetY) > 0.12 * box.height;
    if (small || offCenter) svgIconOccupancy.push({
      selector: path(element), status: "candidate", small, offCenter,
      slot: { width: round(box.width), height: round(box.height) },
      inkBounds: { x: round(left - box.rect.left), y: round(top - box.rect.top),
        width: round(right - left), height: round(bottom - top) },
      occupancy: { x: round(x), y: round(y) }, centerOffset: { x: round(offsetX), y: round(offsetY) }
    });
  };

  const nearDuplicateColors = [];
  const accentColorOveruse = [];
  const paintStates = [
    ":disabled", ":checked", ":focus", "[hidden]", "[inert]", "[aria-hidden=true]", "[aria-disabled=true]",
    "[aria-invalid]:not([aria-invalid=false])", "[aria-busy=true]", "[aria-current]", "[aria-selected]",
    "[aria-pressed]", "[aria-checked]", "[aria-live]:not([aria-live=off])", "[data-status]",
    "[role~=alert]", "[role~=status]", "[role~=progressbar]", "[role~=meter]",
    "figure", "svg", "canvas", "img", "[role~=img]"
  ].join(",");
  const palette = new Map();
  // Compare opaque sRGB paints in OKLab so equal RGB steps do not imply equal visual differences.
  const paletteColor = rgb => {
    const key = rgb.slice(0, 3).join(",");
    if (!palette.has(key)) {
      const [r, g, b] = rgb.slice(0, 3).map(channel => {
        const value = channel / 255;
        return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
      });
      const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
      const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
      const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
      const lightness = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
      const a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
      const bAxis = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
      palette.set(key, { key, rgb, lightness, a, b: bAxis, chroma: Math.hypot(a, bAxis), hue: Math.atan2(bAxis, a) });
    }
    return palette.get(key);
  };
  const opaquePaint = paint => {
    const rgb = color(paint);
    return rgb?.[3] === 1 ? paletteColor(rgb) : null;
  };
  const paletteBackdrop = (entry, includeSelf) => {
    for (const node of entry.ancestors.slice(includeSelf ? 0 : 1)) {
      const css = style(node);
      if (css.display === "contents") continue;
      const rgb = color(css.backgroundColor);
      if (!rgb || css.backgroundImage !== "none" || (rgb[3] > 0 && rgb[3] < 1)) return null;
      if (rgb[3] === 1) {
        if (css.backgroundClip !== "border-box" || (node !== entry.element && css.display === "inline")) return null;
        return paletteColor(rgb);
      }
    }
    // A shared transparent canvas is comparable within a single snapshot.
    return { key: "canvas" };
  };
  const inspectColorPeers = (parent, children) => {
    if (forcedColors || !parent || children.length < 2 || children.length > 48 ||
        reviewedChildCounts.get(parent) !== parent.childElementCount) return;
    if (nearDuplicateColors.length >= reviewLimit && accentColorOveruse.length >= reviewLimit) return;
    const peers = [];
    for (const entry of children) {
      const { element, css, ancestors, fragments, isControl } = entry;
      if (element.matches(":focus-within") || element.closest(paintStates) || css.backgroundImage !== "none" ||
          ancestors.some(node => blockEffects(style(node)) || transformed(style(node))) ||
          hasGeneratedContent(element)) continue;
      const box = clippedVisibleBox(element);
      if (!box || box.width < 12 || box.height < 8 ||
          box.width * box.height < box.rect.width * box.rect.height / 2) continue;
      const ownText = Boolean(fragments?.length);
      const fill = css.backgroundClip === "border-box" ? opaquePaint(css.backgroundColor) : null;
      const foreground = ownText && css.textShadow === "none" && parseFloat(css.webkitTextStrokeWidth) === 0 &&
        (!css.webkitTextFillColor || css.webkitTextFillColor === css.color) ? opaquePaint(css.color) : null;
      const borderPaint = css.borderTopColor;
      const border = css.borderImageSource === "none" && sides.every(side =>
        css["border" + side + "Color"] === borderPaint && css["border" + side + "Style"] === "solid" &&
        parseFloat(css["border" + side + "Width"]) >= 1) ? opaquePaint(borderPaint) : null;
      if (!ownText && !isControl && !fill && !border) continue;
      peers.push({ entry, fill, foreground, border, ownText });
    }

    const groups = new Map();
    const samplePaint = (peer, paint, kind) => {
      if (!paint) return;
      const { entry } = peer;
      const { css, element } = entry;
      const surface = paletteBackdrop(entry, kind === "foreground");
      if (!surface || surface.key === paint.key) return;
      // Separate text hierarchy and explicit semantics even when tags coincide.
      const role = [kind, element.localName, element.getAttribute("role"), element.type,
        Number.parseFloat(css.fontSize), css.fontWeight, surface.key].join("|");
      if (!groups.has(role)) groups.set(role, { kind, colors: new Map() });
      const { colors } = groups.get(role);
      if (!colors.has(paint.key)) colors.set(paint.key, { paint, examples: [] });
      colors.get(paint.key).examples.push(element);
    };
    if (nearDuplicateColors.length < reviewLimit) {
      for (const peer of peers) {
        samplePaint(peer, peer.fill, "fill");
        samplePaint(peer, peer.foreground, "foreground");
        samplePaint(peer, peer.border, "border");
      }
      for (const { kind, colors } of groups.values()) {
        const samples = [...colors.values()];
        for (let index = 0; index < samples.length; index++) {
          const first = samples[index];
          for (const second of samples.slice(index + 1)) {
            if (nearDuplicateColors.length >= reviewLimit) break;
            const a = first.paint;
            const b = second.paint;
            const distance = Math.hypot(a.lightness - b.lightness, a.a - b.a, a.b - b.b);
            if (distance > 0.02) continue;
            nearDuplicateColors.push({
              selector: path(parent), paint: kind, distance: Math.round(distance * 10000) / 10000,
              colors: [a.rgb.slice(0, 3), b.rgb.slice(0, 3)],
              sampleCounts: [first.examples.length, second.examples.length],
              sampleSelectors: [path(first.examples[0]), path(second.examples[0])]
            });
          }
        }
      }
    }

    const accentPeers = peers.filter(({ entry, fill, ownText }) => ownText || entry.isControl || fill);
    if (accentColorOveruse.length >= reviewLimit || accentPeers.length < 3) return;
    const emphases = [];
    for (const { entry, fill, foreground } of accentPeers) {
      const { css, element, isControl } = entry;
      const prominentText = !element.matches("a[href], [role~=link]") &&
        (isControl || Number.parseFloat(css.fontSize) >= 18 || Number(css.fontWeight) >= 600);
      const kind = fill?.chroma >= 0.1 ? "fill" : "foreground";
      const paint = kind === "fill" ? fill : prominentText ? foreground : null;
      if (!paint || paint.chroma < 0.1) continue;
      const surface = paletteBackdrop(entry, kind === "foreground");
      if (!surface || (surface.rgb &&
          Math.abs(paint.lightness - surface.lightness) < 0.26)) continue;
      emphases.push({ element, hue: paint.hue, kind });
    }
    const angularLimit = 20 * Math.PI / 180;
    let strongest = [];
    for (const reference of emphases) {
      const family = emphases.filter(({ hue }) => Math.acos(Math.cos(hue - reference.hue)) <= angularLimit);
      if (family.length > strongest.length) strongest = family;
    }
    if (strongest.length < 3 || strongest.length / accentPeers.length < 0.6) return;
    accentColorOveruse.push({
      selector: path(parent), peerCount: accentPeers.length, accentCount: strongest.length,
      fillCount: strongest.filter(({ kind }) => kind === "fill").length,
      sampleSelectors: strongest.slice(0, 5).map(({ element }) => path(element))
    });
  };

  const avatarTextProportion = [];
  const modalHeaderCollision = [];
  const cornerActionDrift = [];
  const cornerSamples = [];
  const avatarSelector = "[data-avatar], [class~=avatar], [class~=Avatar], [class~=user-avatar]";
  const graphicSelector = "img, svg, [role~=img]";
  const inspectAvatar = ({ element, rect, css, ancestors }) => {
    if (avatarTextProportion.length === reviewLimit || !element.matches(avatarSelector) ||
        css.writingMode !== "horizontal-tb" || ancestors.some(node => transformed(style(node)))) return;
    const row = element.parentElement;
    const peers = reviewChildren.get(row);
    if (!peers || peers.length !== 2 || incompleteSubtree.has(row) || !clippedVisibleBox(element)) return;
    // Require a single portrait slot with one adjacent text block in the same row.
    const portrait = element.matches(graphicSelector) || css.backgroundImage !== "none" ||
      (reviewChildren.get(element) || []).some(entry => entry.element.matches(graphicSelector));
    if (!portrait || rect.width < rect.height * 0.8 || rect.width > rect.height * 1.25) return;
    const label = peers.find(entry => entry.element !== element);
    if (label.isControl || label.css.writingMode !== "horizontal-tb" || !clippedVisibleBox(label.element)) return;
    const fragments = [...label.fragments];
    for (const child of reviewChildren.get(label.element) || []) {
      if (child.isControl || child.element.matches(graphicSelector)) return;
      fragments.push(...child.fragments);
    }
    if (!fragments.length || fragments.length > 12) return;
    const lines = fragments.map(fragment => fragment.top).sort((a, b) => a - b)
      .filter((top, index, starts) => index === 0 || top - starts[index - 1] > geometryThreshold);
    if (lines.length > 2) return;
    const text = edgesOf(fragments);
    const blockHeight = text.bottom - text.top;
    const gap = Math.max(text.left - rect.right, rect.left - text.right);
    if (gap < -tolerance || gap > 40 ||
        Math.abs(verticalCenter(text) - verticalCenter(rect)) > Math.max(4, blockHeight * 0.25)) return;
    const ratio = rect.height / blockHeight;
    // Single-line identity labels commonly use a larger icon slot.
    if (ratio >= 0.55 && ratio <= (lines.length === 1 ? 3 : 1.9)) return;
    avatarTextProportion.push({
      selector: path(element), textSelector: path(label.element),
      avatarHeight: round(rect.height), textBlockHeight: round(blockHeight), lineCount: lines.length, ratio: round(ratio)
    });
  };

  const headingSelector = "h1,h2,h3,h4,h5,h6,[role~=heading]";
  const dialogSelector = "dialog[open], [role~=dialog], [role~=alertdialog]";
  const sheetHeaderVisibility = [];
  const selectedOptionVisibility = [];
  const choiceListSelector = "[role~=listbox], [role~=radiogroup]";
  const dialogTitle = dialog => {
    const labels = (dialog.getAttribute("aria-labelledby") || "").trim().split(/\s+/);
    const heading = labels.length === 1 && labels[0] ? document.getElementById(labels[0]) :
      dialog.querySelector(headingSelector);
    return heading?.closest(dialogSelector) === dialog ? heading : null;
  };
  const dialogCloseButton = button => {
    const name = (button.getAttribute("aria-label") || button.getAttribute("title") ||
      button.textContent).trim();
    return /^(close|dismiss)( (this )?(dialog|modal|window))?$/i.test(name) ||
      ["close", "request-close"].includes(button.getAttribute("command"));
  };
  const verticalVisibility = (entry, scroller) => {
    const scrollBox = clientBox(scroller);
    const visibleHeight = Math.max(0, Math.min(entry.rect.bottom, scrollBox.bottom) -
      Math.max(entry.rect.top, scrollBox.top));
    const edge = entry.rect.top < scrollBox.top ? "above" :
      entry.rect.bottom > scrollBox.bottom ? "below" : null;
    return { visibleFraction: round(visibleHeight / entry.rect.height), edge };
  };
  const usableScrollRegion = node => {
    if (!isScrollRegion(node, style(node))) return false;
    const viewport = clippedVisibleBox(node);
    return Boolean(viewport && viewport.width >= 24 && viewport.height >= 24);
  };
  const inspectSheetHeader = entry => {
    if (sheetHeaderVisibility.length >= reviewLimit) return;
    const { element, ancestors, rect } = entry;
    if (!element.matches(headingSelector + ", " + buttonSelector)) return;
    const dialog = element.closest(dialogSelector);
    if (!dialog || !reviewEntries.has(dialog) || dialog.matches("[aria-hidden=true]") ||
        (dialog.localName !== "dialog" && dialog.getAttribute("aria-modal") !== "true")) return;
    if (ancestors.some(node => transformed(style(node)))) return;
    const kind = element.matches(headingSelector) ? "title" : "close";
    const scroller = ancestors.slice(1).find(node => dialog.contains(node) && usableScrollRegion(node));
    if (!scroller || scroller.scrollTop <= geometryThreshold) return;
    if (kind === "title" && element !== dialogTitle(dialog)) return;
    if (kind === "close" && (!dialogCloseButton(element) ||
        (!element.closest("header, [data-dialog-header]") &&
          rect.top - clientBox(scroller).top + scroller.scrollTop > 96))) return;
    const visibility = verticalVisibility(entry, scroller);
    if (visibility.edge !== "above" || visibility.visibleFraction >= 0.5) return;
    sheetHeaderVisibility.push({
      selector: path(dialog), headerPartSelector: path(element), scrollRegionSelector: path(scroller),
      kind, visibleFraction: visibility.visibleFraction, scrollTop: round(scroller.scrollTop)
    });
  };
  const inspectSelectedOption = entry => {
    if (selectedOptionVisibility.length >= reviewLimit) return;
    const { element, ancestors } = entry;
    const list = element.closest(choiceListSelector);
    if (!list || !reviewEntries.has(list) || element.closest("[aria-hidden=true], [inert]") ||
        ancestors.some(node => transformed(style(node)))) return;
    const isSelected = list.matches("[role~=listbox]") ?
      element.matches("[role~=option][aria-selected=true]") :
      element.matches("[role~=radio][aria-checked=true], input[type=radio]:checked");
    if (!isSelected) return;
    const dialog = list.closest(dialogSelector);
    const scroller = ancestors.slice(1).find(node => (list.contains(node) ||
      (dialog && dialog.contains(node) && node.contains(list))) && usableScrollRegion(node));
    if (!scroller) return;
    const visibility = verticalVisibility(entry, scroller);
    if (!visibility.edge || visibility.visibleFraction >= 0.5) return;
    selectedOptionVisibility.push({
      selector: path(element), listSelector: path(list), scrollRegionSelector: path(scroller),
      ...visibility, scrollTop: round(scroller.scrollTop)
    });
  };
  const inspectModalHeader = ({ element, css, rect, ancestors }) => {
    if (modalHeaderCollision.length === reviewLimit || !element.matches(dialogSelector) ||
        incompleteSubtree.has(element) || !clippedVisibleBox(element) ||
        ancestors.some(node => transformed(style(node))) ||
        (element.localName !== "dialog" && element.getAttribute("aria-modal") !== "true")) return;
    const heading = dialogTitle(element);
    if (!heading || !reviewEntries.has(heading)) return;
    const header = heading.closest("header, [data-dialog-header]");
    const title = [];
    const pending = [reviewEntries.get(heading)];
    while (pending.length && title.length < 24) {
      const entry = pending.pop();
      for (const fragment of entry.fragments) {
        const visible = visibleLayoutBox(fragment, entry.ancestors, viewportBox);
        if (overlaps(visible)) title.push(visible);
      }
      const children = reviewChildren.get(entry.element) || [];
      if (children.length + pending.length > 24) return;
      pending.push(...children);
    }
    if (!title.length || pending.length || title[0].top - rect.top > Math.min(96, rect.height / 2)) return;
    for (const close of element.querySelectorAll(buttonSelector)) {
      if (modalHeaderCollision.length === reviewLimit) break;
      if (close.closest(dialogSelector) !== element || !reviewEntries.has(close)) continue;
      if (!dialogCloseButton(close)) continue;
      const entry = reviewEntries.get(close);
      const button = visibleLayoutBox(entry.rect, entry.ancestors.slice(1), viewportBox);
      if (!overlaps(button) || (!header?.contains(close) && button.top - rect.top > Math.min(96, rect.height / 2))) continue;
      const overlap = title.map(fragment => intersect(fragment, button)).find(overlaps);
      if (!overlap) continue;
      modalHeaderCollision.push({
        selector: path(element), titleSelector: path(heading), closeSelector: path(close),
        overlapWidth: round(overlap.right - overlap.left), overlapHeight: round(overlap.bottom - overlap.top)
      });
    }
  };

  const mediaCardSelector = "article, [role~=article], [class~=card], [data-card]";
  const mediaSelector = "img, video, picture, [role~=img]";
  const inspectCornerAction = ({ element, css, rect, ancestors }) => {
    if (cornerSamples.length === reviewLimit || css.position !== "absolute" ||
        !element.matches(buttonSelector + ", a[href], [role~=link]") ||
        ancestors.some(node => transformed(style(node)))) return;
    const card = element.closest(mediaCardSelector);
    const anchor = element.offsetParent;
    if (!card || !anchor || !card.contains(anchor) || incompleteSubtree.has(card) ||
        !reviewEntries.has(anchor) || !clippedVisibleBox(element)) return;
    const media = (reviewChildren.get(anchor) || []).filter(entry =>
      entry.element.matches(mediaSelector) && entry.rect.width >= 64 && entry.rect.height >= 64);
    if (media.length !== 1 || media[0].element.contains(element)) return;
    const image = media[0].rect;
    const hit = intersect(rect, image);
    if ((hit.right - hit.left) * (hit.bottom - hit.top) < rect.width * rect.height * 0.65 ||
        !overlaps(hit)) return;
    const insets = {
      left: round(rect.left - image.left), right: round(image.right - rect.right),
      top: round(rect.top - image.top), bottom: round(image.bottom - rect.bottom)
    };
    cornerSamples.push({
      selector: path(element), cardSelector: path(card), anchorSelector: path(anchor),
      mediaSelector: path(media[0].element), mediaWidth: round(image.width),
      insets, kind: element.localName, role: element.matches(buttonSelector) ? "button" : "link"
    });
  };

  const bannerActionOverflow = [];
  const listMarkerAlignment = [];
  const informationBannerSelector = "[role~=alert], [role~=status], [data-banner], .info-banner, .banner";
  const bannerActionSelector = buttonSelector + ", a[href], [role~=link]";
  const inspectBannerAction = ({ element, rect, ancestors }) => {
    if (bannerActionOverflow.length === reviewLimit || !element.matches(bannerActionSelector)) return;
    const banner = element.parentElement?.closest(informationBannerSelector);
    const bannerEntry = banner && reviewEntries.get(banner);
    if (!bannerEntry || banner.closest("[aria-hidden=true], [inert]") || !clippedVisibleBox(banner)) return;

    const lineage = ancestors.slice(0, ancestors.indexOf(banner) + 1);
    const inside = lineage.slice(0, -1);
    const absolute = inside.filter(node => style(node).position === "absolute");
    const anchor = absolute[0]?.offsetParent;
    if (absolute.length > 1 || (absolute.length === 1 && (!anchor || !banner.contains(anchor))) ||
        lineage.some(node => {
          const css = style(node);
          return (node !== banner && ["fixed", "sticky"].includes(css.position)) ||
            transformed(css) || activeMenus.has(node) || node.matches(menuSelector + ", [popover]") ||
            css.writingMode !== "horizontal-tb";
        })) return;

    for (const axis of ["x", "y"]) {
      if (bannerActionOverflow.length === reviewLimit) return;
      const overflow = node => axis === "x" ? style(node).overflowX : style(node).overflowY;
      const barriers = lineage.slice(1).filter(node => {
        const css = style(node);
        return (!anchor || node.contains(anchor)) && css.display !== "contents" &&
          css.display !== "inline" && node.clientWidth && node.clientHeight;
      });
      // Judge the action relative to the banner, independently of page scrolling.
      if (barriers.some(node => verticalScroller(overflow(node)) &&
        (axis === "x" ? node.scrollWidth - node.clientWidth : node.scrollHeight - node.clientHeight) > geometryThreshold)) continue;
      let largest;
      for (const node of barriers) {
        const clipped = clipAxes(overflow(node));
        // An intentionally overhanging absolute action can still be usable.
        if (!clipped && (node !== banner || anchor)) continue;
        const box = clipped ? clientBox(node) : bannerEntry.rect;
        const start = axis === "x" ? box.left - rect.left : box.top - rect.top;
        const end = axis === "x" ? rect.right - box.right : rect.bottom - box.bottom;
        const excess = Math.max(start, end);
        if (excess > geometryThreshold && (!largest || (clipped && !largest.clipped) ||
            (clipped === largest.clipped && excess > largest.excess))) {
          largest = { node, excess, clipped, edge: start >= end ? (axis === "x" ? "left" : "top") :
            (axis === "x" ? "right" : "bottom") };
        }
      }
      if (largest) bannerActionOverflow.push({
        selector: path(banner), actionSelector: path(element), boundarySelector: path(largest.node),
        axis, edge: largest.edge, excess: round(largest.excess), clipped: largest.clipped
      });
    }
  };

  const listSelector = "ul, ol, [role~=list]";
  const listItemSelector = "li, [role~=listitem]";
  const explicitMarkerSelector = "[data-list-marker], .list-marker, .bullet";
  const markerEntry = ({ element }) => element.matches(explicitMarkerSelector) ||
    (element.matches('[aria-hidden="true"]') && (element.matches("svg, img") ||
      (element.childNodes.length === 1 && element.firstChild.nodeType === Node.TEXT_NODE &&
        /^[•◦▪▫‣–—●○✓✔]$/u.test(element.firstChild.nodeValue.trim()))));
  const inspectListMarker = ({ element, css, ancestors }) => {
    if (listMarkerAlignment.length === reviewLimit || !element.matches(listItemSelector) ||
        css.writingMode !== "horizontal-tb" || incompleteSubtree.has(element) ||
        ancestors.some(node => transformed(style(node))) || !clippedVisibleBox(element)) return;
    const list = element.parentElement?.closest(listSelector);
    if (!list || !reviewEntries.has(list) || element.closest("[aria-hidden=true], [inert]")) return;
    // Browser-generated list markers and pseudo-elements do not have a range box.
    if (css.display === "list-item" && (css.listStyleType !== "none" || css.listStyleImage !== "none")) return;
    const children = reviewChildren.get(element) || [];
    const markers = children.filter(markerEntry);
    if (markers.length !== 1 || children.length > 16) return;
    const { element: marker, rect: markerRect } = markers[0];
    if (!clippedVisibleBox(marker) || markerRect.width < 2 || markerRect.height < 2 ||
        markerRect.width > 28 || markerRect.height > 28) return;

    const item = reviewEntries.get(element);
    const pending = [[item, 0]];
    const fragments = [];
    let inspected = 0;
    while (pending.length && inspected++ < 24) {
      const [entry, depth] = pending.shift();
      const children = (reviewChildren.get(entry.element) || []).filter(child => child.element !== marker);
      if (children.length + pending.length > 24 ||
          (depth > 0 && (entry.element.matches(listSelector + "," + listItemSelector) || isLayer(entry.css)))) return;
      for (const part of entry.fragments) {
        const visible = visibleLayoutBox(part, entry.ancestors, viewportBox);
        if (visible.right - visible.left < part.width - tolerance ||
            visible.bottom - visible.top < part.height - tolerance) return;
        fragments.push(part);
        if (fragments.length > 20) return;
      }
      // Separate content blocks can legitimately have their own indentation.
      const blocks = children.filter(child => child.css.display !== "contents" && !child.css.display.startsWith("inline"));
      if (blocks.length > 1 || (blocks.length === 1 && (entry.fragments.length || children.length !== 1))) return;
      pending.push(...children.map(child => [child, depth + 1]));
    }
    if (pending.length || fragments.length < 2) return;

    const lines = [];
    for (const part of fragments.sort((first, second) => verticalCenter(first) - verticalCenter(second))) {
      const line = lines[lines.length - 1];
      if (line && Math.abs(verticalCenter(line) - verticalCenter(part)) <= Math.max(3, part.height * 0.25)) {
        lines[lines.length - 1] = edgesOf([line, part]);
      } else {
        lines.push(part);
      }
    }
    if (lines.length < 2 || lines.length > 10) return;
    const first = lines[0];
    const lineHeight = first.bottom - first.top;
    if (lines.some((line, index) => index > 0 && line.top < lines[index - 1].bottom - lineHeight * 0.2)) return;
    const rtl = css.direction === "rtl";
    const start = rect => rtl ? -rect.right : rect.left;
    const markerEnd = rtl ? -markerRect.left : markerRect.right;
    const gap = start(first) - markerEnd;
    if (gap < -tolerance || gap > 32) return;

    const markerCenterOffset = verticalCenter(markerRect) - verticalCenter(first);
    // Require a meaningful movement toward the marker, so intentional deeper
    // indentation in the body of the item does not become a signal.
    const largestIndentLoss = Math.max(0, ...lines.slice(1).map(line => start(first) - start(line)));
    const markerMisaligned = Math.abs(markerCenterOffset) > Math.max(5, lineHeight * 0.35);
    const indentMisaligned = largestIndentLoss > Math.max(5, lineHeight * 0.3);
    if (markerMisaligned || indentMisaligned) listMarkerAlignment.push({
      selector: path(element), listSelector: path(list), markerSelector: path(marker),
      lineCount: lines.length, markerCenterOffset: round(markerCenterOffset),
      largestIndentLoss: round(largestIndentLoss), markerMisaligned, indentMisaligned
    });
  };

  const frameBoundarySelector = 'dialog, [role~=dialog], [aria-modal=true], fieldset, table, nav, [role~=navigation], [popover]';
  const inspectNestedFrames = (entry, separation) => {
    if (nestedFrames.length === reviewLimit) return;
    const { element, rect, ancestors } = entry;
    if (element.matches(frameBoundarySelector) || !fullyVisibleBox(element, rect) || element.getClientRects().length !== 1) return;
    // Cross one layout wrapper. Wider gaps and partial-width children are independent surfaces.
    for (const outer of ancestors.slice(1, 3)) {
      if (outer.matches(frameBoundarySelector)) return;
      if (!separation.get(outer)?.frame) continue;
      const { rect: outerRect } = reviewEntries.get(outer);
      if (!fullyVisibleBox(outer, outerRect) || outer.getClientRects().length !== 1 ||
          rect.width < outerRect.width * 0.7 || rect.height < outerRect.height * 0.7) return;
      const inset = {
        top: round(rect.top - outerRect.top),
        right: round(outerRect.right - rect.right),
        bottom: round(outerRect.bottom - rect.bottom),
        left: round(rect.left - outerRect.left)
      };
      if (Object.values(inset).every(gap => gap >= 1 && gap <= 24)) {
        nestedFrames.push({ outerSelector: path(outer), innerSelector: path(element), inset });
      }
      return;
    }
  };
  const selectionFill = ({ fill, behind }) => {
    if (fill?.[3] === 1) return fill;
    if (!fill || !behind) return null;
    return [...behind.slice(0, 3).map((channel, index) => channel + (fill[index] - channel) * fill[3]), 1];
  };
  const selectionIndicators = item => {
    if (incompleteSubtree.has(item)) return [];
    return (reviewChildren.get(item) || []).filter(({ element, css, rect }) => {
      if (!element.matches('[aria-hidden="true"]') || rect.width < 2 || rect.width > 28 ||
          rect.height < 2 || rect.height > 28 || blockEffects(css) || transformed(css) ||
          !fullyVisibleBox(element, rect)) return false;
      const checkmark = /^\s*[✓✔]\s*$/u.test(element.textContent);
      const explicitPainted = element.matches("[data-selection-indicator]") &&
        (element.matches("svg, img") || element.querySelector("svg, img") || element.textContent.trim() ||
          color(css.backgroundColor)?.[3] > 0);
      return checkmark || explicitPainted;
    });
  };
  const inspectRedundantSelection = (selection, children, selectedPaint) => {
    if (redundantSelection.length === reviewLimit) return;
    const { element, rect } = selection;
    const comparison = children.find(other =>
      selectionPeer(element, other.element, selectedPaint.state) &&
      Math.abs(other.rect.width - rect.width) <= Math.max(4, rect.width * 0.1) &&
      Math.abs(other.rect.height - rect.height) <= Math.max(4, rect.height * 0.1) &&
      measurableEdgePaint(other));
    if (!comparison) return;
    const peerPaint = separationPaint(comparison);
    const fillDelta = round(colorDelta(selectionFill(selectedPaint), selectionFill(peerPaint)));
    const borderSideCount = selectedPaint.borders.length;
    const peerEdges = inspectEdgePaint(comparison, "selected", peerPaint);
    const edges = selectedPaint.cues.filter(cue => !peerEdges.some(peer => peer.side === cue.side));
    const indicators = selectionIndicators(element);
    const indicatorSelector = indicators.length === 1 && !incompleteSubtree.has(comparison.element) &&
      !selectionIndicators(comparison.element).length ? path(indicators[0].element) : null;
    const cues = [];
    if (fillDelta >= 8) cues.push("fill");
    if (borderSideCount === 4 && peerPaint.borders.length < 4) cues.push("frame");
    // A distinct side of a frame belongs to that same border treatment.
    if (edges.some(cue => cue.source !== "border" || !cues.includes("frame"))) cues.push("rail");
    if (indicatorSelector) cues.push("indicator");
    if (cues.length >= 2) redundantSelection.push({
      selector: path(element), comparisonSelector: path(comparison.element), cues, edges, fillDelta, borderSideCount,
      ...(indicatorSelector && { indicatorSelector })
    });
  };
  const separation = new Map();
  const selectionPaints = new Map();
  for (const entry of reviewElements) {
    const { element, css } = entry;
    if (isScrollRegion(element, css)) inspectScrollRegion(entry);
    inspectComponentOverflow(entry);
    inspectShadowDensity(entry);
    inspectSvgIcon(entry);
    inspectBannerAction(entry);
    inspectListMarker(entry);
    inspectAvatar(entry);
    inspectModalHeader(entry);
    inspectSheetHeader(entry);
    inspectSelectedOption(entry);
    if (compareCorners) inspectCornerAction(entry);
    inspectFloatingLabel(entry);
    inspectRowAction(entry);
    inspectExpandedMenu(entry);
    inspectFixedBottomNavigation(entry);
    const selection = inspectAccentEdges(entry);
    if (selection) selectionPaints.set(element, selection);
    const paint = inspectSeparation(entry);
    if (paint) separation.set(element, paint);
  }
  inspectFixedCtas();
  componentOverflow.push(...localComponents.values());
  for (const [key, node] of clippedComponentNodes) {
    const overflow = localComponents.get(key);
    const constraint = pixelConstraint(node, overflow.axis);
    if (constraint) fixedSizeContentOverflow.push({ ...overflow, constraint });
  }
  const reportRepeated = (signals, parent, members) => {
    if (members.length < 3 || signals.length === reviewLimit) return;
    signals.push({ selector: path(parent), count: members.length, sampleSelectors: members.slice(0, 3).map(path) });
  };
  for (const [parent, children] of reviewChildren) {
    if (!parent) continue;
    inspectColorPeers(parent, children);
    inspectRepeatedShadows(parent, children);
    inspectPeerButtons(parent, children);
    inspectRepeatedContent(parent, children);
    const dividers = new Map();
    const frames = [];
    for (const child of children) {
      const { element } = child;
      const selection = selectionPaints.get(element);
      if (selection) inspectRedundantSelection(child, children, selection);
      const paint = separation.get(element);
      if (paint?.frame) {
        frames.push(element);
        inspectNestedFrames(child, separation);
      }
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
      tabPanelMismatches, impossibleCalendarDates, carouselIndicatorMismatch, nearDuplicateColors, accentColorOveruse,
      shadowDensity, svgIconOccupancy,
      nestedRadii, headingWrap, mobileMetadataReadability, scrollRegions, repeatedDividers, repeatedFrames, redundantSeparation, accentEdges, nestedFrames, redundantSelection,
      componentOverflow, buttonSizeOutliers, iconTextAlignment, repeatedContent, fixedBottomNavigation,
      truncatedText, topHeaderObstruction, mapMarkerOverlap, cardDimensionOutliers,
      floatingLabelOverlap, rowActionOverflow, expandedMenuObstruction,
      iconToLineHeightMismatch, mobileMenuAlignment, calendarHeaderVisibility,
      avatarTextProportion, modalHeaderCollision, fixedSizeContentOverflow, cornerActionDrift,
      sheetHeaderVisibility, selectedOptionVisibility, bannerActionOverflow, listMarkerAlignment,
      buttonLabelOverflow, fixedCtaObstruction, decorativeUnderlineMismatch
    },
    ...(compareCorners && { cornerSamples }),
    ...primary,
    ...neighborSample
  };
}
