// Test helper for tests/test_site_inputs.py: runs the page's importer, stop lab and saved
// strategies on unusual input. The test prepends the page's own code to this file.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const out = {};
out.files = input.files.map(function (text) {
  const t = readExport(text).table;
  const res = tradesFromTable(t, { pnl: t.cols.pnl, fees: [], group: -1, time: t.cols.time });
  return {
    dayFirst: t.dayFirst, values: res.values, times: res.times, entries: res.entryTimes,
    unit: res.unit, time: t.cols.time >= 0 ? t.header[t.cols.time] : null
  };
});
out.bars = input.bars.map(function (text) {
  const p = parseBars(text);
  return p && p.bars.map(function (b) { return [b.clock, b.utc, b.o, b.c]; });
});
out.times = input.times.map(function (s) { return parseTime(s); });
out.stamps = input.stamps.map(function (s) { return readStamp(s); });
out.numbers = input.numbers.map(function (c) { return parseNumber(c[0], c[1]); });
out.pasted = input.pasted.map(parsePasted);
const tos = readExport(input.thinkorswim).table;
out.tos = fifoTrades(tos, tos.cols, null).entryTimes;
const list = [makeSaved("constructor", [1, 2, 3, 4, 5, 6, 7, 8, 9, -1], "$", 1, 0).item];
out.saved = parseSaved(serializeSaved(list)).map(function (s) { return s.name; });
out.belong = input.belong.map(function (c) {
  const entries = c.symbols.map(function (s) { return { symbol: s, qty: 1 }; });
  const b = tradesForBars(entries, c.bars, c.pick);
  return [b.root, b.left, b.entries.map(function (e) { return e.point || 0; })];
});
// Two identical long trades, one MNQ and one NQ, each losing a 2-point stop.
const bars = [{ o: 100, h: 100.5, l: 99, c: 100 }, { o: 100, h: 100, l: 97, c: 98 }];
const pair = tradesForBars([{ symbol: "MNQU6", qty: 1, side: 1, entryPrice: 100 },
  { symbol: "NQU6", qty: 1, side: 1, entryPrice: 100 }], "NQ", "").entries;
out.scan = stopScan(
  { times: [0, 60000], matched: pair.map(function (e) { return { trade: e, index: 0, entryTime: 0, atOpen: true }; }) },
  bars,
  {
    spec: INSTRUMENTS.MNQ, stops: [8], targetTicks: 0, breakevenTicks: 0, maxHoldMs: 1e9, gapMs: 1e9,
    setups: 1, feePerContract: 0
  }
).rows[0].values;
console.log(JSON.stringify(out));
