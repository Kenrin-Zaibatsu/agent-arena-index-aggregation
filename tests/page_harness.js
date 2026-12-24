// Runs the script of the reader page without a browser and prints, as JSON,
// what the page shows after each step it is asked to take.
//
//     node tests/page_harness.js <page.html> '<JSON list of steps>'
//
// A step is {name, via, value}:
//   via "range"   the slider is moved: its value is set and its `input` listeners are called
//   via "number"  the number box is filled in: its value is set and its `change` listeners are called
//   via "button"  the button with the id in `value` is clicked
//   via "resize"  the chart's box gets the width in `value` and the window's `resize` listeners are called
//
// The page's elements are replaced by plain objects that remember what the
// script wrote into them and which listeners it added. Every step goes
// through a listener that the script itself added, so a control that the
// script does not listen to shows up as a step that changes nothing.
// This file checks nothing itself: tests/test_page.py compares its output
// with values worked out in Python.
"use strict";
const fs = require("fs");

const html = fs.readFileSync(process.argv[2], "utf8");
const steps = JSON.parse(process.argv[3] || "[]");
const found = html.match(/<script>([\s\S]*?)<\/script>/);
if (!found) {
  console.error("no script in the page");
  process.exit(2);
}

function node(tag) {
  const n = {
    tag, attrs: {}, children: [], text: "", value: "", className: "", clientWidth: 720, listeners: {},
    disabled: true,   // the controls are written into the page switched off; the script switches them on
    setAttribute(key, value) { this.attrs[key] = String(value); },
    getAttribute(key) { return key in this.attrs ? this.attrs[key] : null; },
    appendChild(child) { this.children.push(child); return child; },
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
  };
  Object.defineProperty(n, "textContent", {
    get() { return this.text + this.children.map(c => c.textContent).join(""); },
    set(v) { this.text = String(v); this.children = []; },
  });
  return n;
}

const byId = {};
const windowListeners = {};
const documentStandIn = {
  createElementNS: (_namespace, tag) => node(tag),
  getElementById: id => byId[id] || (byId[id] = node("#" + id)),
};
const windowStandIn = {
  addEventListener(type, fn) { (windowListeners[type] = windowListeners[type] || []).push(fn); },
};

const page = new Function("document", "window",
  found[1] + "\nreturn {state, DATA};")(documentStandIn, windowStandIn);

const number = text => text === null ? null : Number(text);

function chart() {
  const svg = byId.chart.children[0];
  if (!svg) return null;
  const of = (tag, cls) => svg.children.filter(c => c.tag === tag && (cls === undefined || (c.attrs.class || "").split(" ").includes(cls)));
  const band = of("rect", "band")[0], mid = of("line", "mid")[0];
  return {
    svgs: byId.chart.children.length,
    width: number(svg.attrs.width), height: number(svg.attrs.height), viewBox: svg.attrs.viewBox,
    role: svg.attrs.role, label: svg.attrs["aria-label"],
    band: band && {x: number(band.attrs.x), width: number(band.attrs.width), y: number(band.attrs.y), height: number(band.attrs.height)},
    mid: mid && {x1: number(mid.attrs.x1), x2: number(mid.attrs.x2), y1: number(mid.attrs.y1), y2: number(mid.attrs.y2)},
    lines: svg.children.filter(c => c.tag === "line" && "data-value" in c.attrs).map(c => ({
      value: number(c.attrs["data-value"]), cls: c.attrs.class,
      x1: number(c.attrs.x1), x2: number(c.attrs.x2), y1: number(c.attrs.y1), y2: number(c.attrs.y2)})),
    dots: of("circle").map(c => ({
      row: number(c.attrs["data-row"]), cls: c.attrs.class, cx: number(c.attrs.cx), cy: number(c.attrs.cy),
      r: number(c.attrs.r), title: c.children.map(t => t.textContent).join("")})),
    rowLabels: svg.children.filter(c => c.tag === "text" && "data-label" in c.attrs).map(c => ({
      row: number(c.attrs["data-label"]), text: c.textContent, x: number(c.attrs.x), y: number(c.attrs.y)})),
    texts: svg.children.filter(c => c.tag === "text" && !("data-label" in c.attrs)).map(c => c.textContent),
  };
}

function shot() {
  const cells = page.DATA.rows.map(row => byId["fit-" + row.row]);
  return {
    constant: page.state.c,
    status: byId.status.textContent,
    range: byId["c-range"].value, valuetext: byId["c-range"].getAttribute("aria-valuetext"),
    number: byId["c-number"].value,
    fits: cells.map(c => c.textContent), classes: cells.map(c => c.className),
    chart: chart(),
  };
}

const call = (target, type, event) => {
  const fns = (target === windowStandIn ? windowListeners : target.listeners)[type] || [];
  fns.forEach(fn => fn(event));
  return fns.length;
};

const out = {
  selfcheck: {ok: byId.selfcheck.getAttribute("data-ok"), text: byId.selfcheck.textContent},
  listeners: {
    range: Object.keys(byId["c-range"].listeners), number: Object.keys(byId["c-number"].listeners),
    buttons: page.DATA.presets.map(p => [p.id, Object.keys(byId[p.id] ? byId[p.id].listeners : {})]),
    window: Object.keys(windowListeners),
  },
  // The controls that the script has switched on.
  enabled: ["c-range", "c-number"].concat(page.DATA.presets.map(p => p.id))
    .filter(id => byId[id] && byId[id].disabled === false),
  start: shot(),
  steps: [],
};
steps.forEach(step => {
  let called = 0;
  if (step.via === "range") {
    byId["c-range"].value = String(step.value);
    called = call(byId["c-range"], "input", {target: byId["c-range"]});
  } else if (step.via === "number") {
    byId["c-number"].value = String(step.value);
    called = call(byId["c-number"], "change", {target: byId["c-number"]});
  } else if (step.via === "button") {
    called = call(documentStandIn.getElementById(step.value), "click", {});
  } else if (step.via === "resize") {
    byId.chart.clientWidth = step.value;
    called = call(windowStandIn, "resize", {});
  }
  out.steps.push(Object.assign({name: step.name, called}, shot()));
});
process.stdout.write(JSON.stringify(out));
