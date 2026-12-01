// Test helper for tests/test_site_clock.py: runs the page's clock code on given data.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));

function run(bars, rule) {
  return buildTrades(bars, rule).map(function (t) {
    return [t.entryTime, t.side, t.entryPrice, t.exitPrice, t.exit, t.before, t.pnl, t.exitTime];
  });
}
const files = input.files.map(function (text) {
  const parsed = parseBars(text);
  return { bars: parsed.bars, ahead: addNewYork(parsed.bars) };
});
console.log(JSON.stringify({
  clocks: input.utc.map(newYorkClock),
  ahead: files.map(function (f) { return f.ahead; }),
  newYork: files.map(function (f) {
    return f.ahead && input.rules.map(function (rule) { return run(f.bars, Object.assign({}, rule, { newYork: true })); });
  }),
  own: files.map(function (f) { return input.rules.map(function (rule) { return run(f.bars, rule); }); }),
  aligned: input.aligned.map(function (c) {
    const bars = files[c.file].bars, al = alignEntries(c.entries.map(function (e) {
      return { entry: { clock: e[0], utc: NaN }, exit: { clock: e[0] + 600000, utc: NaN }, side: 1, entryPrice: e[1], exitPrice: e[1], qty: 1, symbol: "" };
    }), bars, 60000, 0.25);
    return { shift: al.shiftMinutes, adjusted: !!al.adjusted, at: al.matched.map(function (m) { return bars[m.index].utc; }) };
  }),
  opening: input.opening.map(function (c) { return openingMinute(c.bars, c.barMs); }),
  keys: [ruleKey(input.rules[0]), ruleKey(Object.assign({ newYork: true }, input.rules[0]))],
  sentences: [describeRule(input.rules[0]), describeRule(Object.assign({ newYork: true }, input.rules[0]))]
}));
