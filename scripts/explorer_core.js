// JavaScript port of the pqcplan exposure model and exact optimizer, for the
// browser explorer. Mirrors pqcplan/model.py and pqcplan/planners.py; the
// Python test tests/test_explorer_js.py checks both give the same numbers.
// Assumed parameters, synthetic inventories: see results/parameters.md.
const BASE_COST_K = 10, HORIZON = 30, SIG_EQ = 5;
const SCALED = ["compensate", "compensate_sig", "retain", "retain_purge", "hybridize"];
const MIGRATE_ACTIONS = ["migrate", "migrate_sig"];
const SCENARIO_SETS = {
  "central-v1": [["early", 8, 0.25], ["central", 15, 0.5], ["late", 25, 0.25]],
  "short-v1": [["early", 5, 0.25], ["central", 7, 0.5], ["late", 9, 0.25]],
};
// Share of an asset's exposure that is data in transit (WAN + LAN), by category.
// Assumption; equals the WAN+LAN shares in pqcplan/harm_sim.py.
const TRANSIT_SHARE = {default: 0.60, ehr_core: 0.40, patient_portal: 0.70, pacs_archive: 0.25,
  imaging_modality: 0.85, bedside_device: 0.90, lab_interface: 0.75, health_exchange: 0.80,
  remote_access_vpn: 0.90, backup_replica: 0.10, billing_payments: 0.65};
// name, cost_factor, effectiveness, delay_years, roles, needs_vendor, lifetime_factor, retroactive
const BASE_ACTIONS = [
  ["defer", 0.0, 0.0, Infinity, ["kex", "sig"], false, 1.0, false],
  ["compensate", 0.15, 0.5, 1.0, ["kex"], false, 1.0, false],
  ["retain", 0.10, 0.0, 1.0, ["kex"], false, 0.5, false],
  ["retain_purge", 0.25, 0.0, 2.0, ["kex"], false, 0.5, true],
  ["hybridize", 0.40, 0.9, 2.0, ["kex"], true, 1.0, false],
  ["migrate", 1.00, 1.0, 4.0, ["kex"], true, 1.0, false, 1.0],
  ["compensate_sig", 0.20, 0.3, 1.0, ["sig"], false, 1.0, false],
  ["migrate_sig", 1.00, 1.0, 5.0, ["sig"], true, 1.0, false],
].map(a => ({name: a[0], cost_factor: a[1], eff: a[2], delay: a[3], roles: a[4], needs_vendor: a[5], lf: a[6], retro: a[7], rest: a[8] || 0.0}));

function pyRound(x) {            // Python round(): half to even
  const r = Math.round(x);
  return (Math.abs(x % 1) === 0.5 && r % 2 !== 0) ? r - 1 : r;
}
function buildActions(effScale, retentionFactor) {
  return BASE_ACTIONS.map(a => {
    let b = Object.assign({}, a);
    if (SCALED.includes(a.name)) {
      b.eff = Math.min(1.0, a.eff * effScale);
      b.lf = Math.min(1.0, Math.max(0.0, 1.0 - (1.0 - a.lf) * effScale));
    }
    if (a.name.startsWith("retain")) b.lf = retentionFactor;
    return b;
  });
}
function isAvailable(asset, action, vendor) {
  if (!action.roles.includes(asset.role)) return false;
  if (action.needs_vendor && asset.vendor_blocked && vendor.mode === "blocked") return false;
  return true;
}
function extraDelay(asset, action, vendor) {
  return (action.needs_vendor && asset.vendor_blocked && vendor.mode === "delayed") ? vendor.delay : 0.0;
}
function actionCost(asset, action) {
  if (action.cost_factor === 0) return 0;
  return Math.max(1, pyRound(BASE_COST_K * asset.complexity * action.cost_factor));
}
function cohortTotal(life0, floor, eff, delay, lf, retro, arrival, window) {
  let total = 0.0;
  for (let cohort = 0; cohort < HORIZON; cohort++) {
    if (window === "before_arrival" && cohort >= arrival) continue;   // recorded after arrival
    let life = life0;
    if (lf < 1.0 && (retro || cohort >= delay)) life = Math.min(life, Math.max(floor, life * lf));
    if (cohort + life <= arrival) continue;
    total += cohort >= delay ? (1.0 - eff) : 1.0;
  }
  return total;
}
function scenarioExposure(asset, action, arrival, delayExtra, opts) {
  const delay = action.delay + delayExtra;
  if (asset.role === "sig") {
    const factor = delay > arrival ? 1.0 : 1.0 - action.eff;
    return asset.weight * SIG_EQ * factor;
  }
  if (!opts.channel) {
    return asset.weight * cohortTotal(asset.life, asset.floor, action.eff, delay, action.lf, action.retro, arrival, opts.window);
  }
  const t = TRANSIT_SHARE[asset.cat] !== undefined ? TRANSIT_SHARE[asset.cat] : TRANSIT_SHARE.default;
  const inTransit = cohortTotal(asset.life, asset.floor, action.eff, delay, 1.0, false, arrival, opts.window);
  const atRest = cohortTotal(asset.life, asset.floor, action.rest, delay, action.lf, action.retro, arrival, opts.window);
  return asset.weight * (t * inTransit + (1.0 - t) * atRest);
}
function expectedExposure(asset, action, scenarios, delayExtra, opts) {
  let s = 0;
  for (const sc of scenarios) s += sc[2] * scenarioExposure(asset, action, sc[1], delayExtra, opts);
  return s;
}
function fullMigrationCost(assets) {
  let t = 0;
  for (const a of assets) {
    const name = a.role === "kex" ? "migrate" : "migrate_sig";
    t += actionCost(a, BASE_ACTIONS.find(x => x.name === name));
  }
  return t;
}
// p: {setName, shift, effScale, retention, mode, delay}
function makeProblem(assets, p) {
  const actions = buildActions(p.effScale, p.retention);
  const scenarios = SCENARIO_SETS[p.setName].map(s => [s[0], Math.max(1.0, s[1] + p.shift), s[2]]);
  const vendor = {mode: p.mode, delay: p.delay};
  const opts = {window: p.window || "before_arrival", channel: p.channel === undefined ? true : p.channel};
  const options = assets.map(a => actions.filter(x => isAvailable(a, x, vendor)).map(x => ({
    id: a.id, action: x.name, cost: actionCost(a, x),
    exposure: expectedExposure(a, x, scenarios, extraDelay(a, x, vendor), opts),
  })));
  return {assets, options, actions, scenarios, vendor};
}
function solveExact(options, budget) {
  const B = Math.floor(budget);
  let dp = new Float64Array(B + 1);
  const back = [];
  for (const opts of options) {
    const nw = new Float64Array(B + 1).fill(Infinity);
    const pick = new Int32Array(B + 1);
    opts.forEach((o, j) => {
      if (o.cost > B) return;
      for (let c = o.cost; c <= B; c++) {
        const cand = dp[c - o.cost] + o.exposure;
        if (cand < nw[c]) { nw[c] = cand; pick[c] = j; }
      }
    });
    dp = nw; back.push(pick);
  }
  const picks = new Array(options.length);
  let c = B;
  for (let i = options.length - 1; i >= 0; i--) {
    const o = options[i][back[i][c]];
    picks[i] = o; c -= o.cost;
  }
  return picks;
}
const makePlan = (method, picks) => ({
  method, picks,
  cost: picks.reduce((s, o) => s + o.cost, 0),
  exposure: picks.reduce((s, o) => s + o.exposure, 0),
});
const deferPicks = pr => pr.options.map(o => o[0]);
const migrationOption = (pr, i) => pr.options[i].find(o => MIGRATE_ACTIONS.includes(o.action)) || null;
function fillInOrder(pr, order, budget) {
  const picks = deferPicks(pr);
  let spent = 0;
  for (const i of order) {
    const m = migrationOption(pr, i);
    if (m === null || spent + m.cost > budget) continue;
    picks[i] = m; spent += m.cost;
  }
  return picks;
}
function planAll(assets, p, budgetFraction) {
  const pr = makeProblem(assets, p);
  const budget = Math.floor(budgetFraction * fullMigrationCost(assets));
  const idx = assets.map((_, i) => i);
  const dEx = i => pr.options[i][0].exposure;
  const order = idx.slice().sort((a, b) => dEx(b) - dEx(a));          // stable, high first
  const restricted = pr.options.map(os => os.filter(o => o.action === "defer" || MIGRATE_ACTIONS.includes(o.action)));
  return {
    problem: pr, budget,
    plans: [
      makePlan("defer_all", deferPicks(pr)),
      makePlan("rank_risk", fillInOrder(pr, order, budget)),
      makePlan("migrate_only_optimal", solveExact(restricted, budget)),
      makePlan("optimizer", solveExact(pr.options, budget)),
    ],
  };
}
if (typeof module !== "undefined") module.exports = {planAll, makeProblem, fullMigrationCost, solveExact};
