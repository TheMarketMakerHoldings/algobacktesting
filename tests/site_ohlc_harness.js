// Test helper for tests/test_site_ohlc.py: runs the page's bar building on given data.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify({
  profit: input.profit.map(function (c) { return profitBars(c.values, c.most); }),
  joined: input.joined.map(function (c) { return joinBars(input.bars, c.from, c.to, c.most); }),
  at: input.at.map(function (t) { return lastBarAt(input.times, t); })
}));
