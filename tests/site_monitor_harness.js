// Test helper for tests/test_site_monitor.py: runs the page's edge monitor on given inputs.
// The test prepends the page's own code (statistics and monitor) to this file.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const plain = function (x) { return Number.isFinite(x) ? x : null; };
console.log(JSON.stringify({
  losses: input.losses.map(function (q) { return quantileLoss(q[0], q[1], q[2], q[3]); }),
  largest: input.largest.map(function (q) { return maxQuantileLoss(q[0], q[1], q[2]); }),
  rates: input.rates.map(function (v) { return plain(fadeRate(v)); }),
  cases: input.cases.map(function (c) {
    const r = edgeMonitor(c[0], c[1], c[2]);
    Object.keys(r).forEach(function (k) { if (typeof r[k] === "number") r[k] = plain(r[k]); });
    return r;
  }),
  order: input.order.map(function (o) { return inTimeOrder(o[0], o[1]); })
}));
