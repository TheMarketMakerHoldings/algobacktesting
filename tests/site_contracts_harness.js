// Test helper for tests/test_site_contracts.py: runs the page's choice of contract on given files.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify({
  markets: input.symbols.map(contractMarket),
  files: input.files.map(function (text) {
    const bars = parseBars(text).bars, ahead = addNewYork(bars), front = frontMonth(bars, !!ahead);
    return front && {
      bars: front.bars.map(function (b) { return [b.utc, b.symbol, b.o, b.c]; }),
      market: front.market, contracts: front.contracts, others: front.others.sort()
    };
  }),
  trades: input.cases.map(function (c) {
    return buildTrades(c.bars, c.rule).map(function (t) { return [t.entryTime, t.side, t.entryPrice]; });
  })
}));
