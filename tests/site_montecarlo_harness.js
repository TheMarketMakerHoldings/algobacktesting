// Test helper for tests/test_site_montecarlo.py: runs the page's Monte Carlo on given trades.
// The test prepends the page's own code (the simulator's random numbers and this block).
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const small = monteCarlo(input.values, 200, 7), again = monteCarlo(input.values, 200, 7);
const many = monteCarlo(input.values, 20000, 11), n = input.values.length;
console.log(JSON.stringify({
  paths: small.paths.slice(0, 5),
  same: JSON.stringify(small) === JSON.stringify(again),
  other: JSON.stringify(small.paths) !== JSON.stringify(monteCarlo(input.values, 200, 8).paths),
  total: small.total,
  beaten: small.beaten,
  ends: small.paths.map(function (p) { return p[n]; }),
  manyEnds: many.paths.map(function (p) { return p[n]; }),
  manyBeaten: many.beaten
}));
