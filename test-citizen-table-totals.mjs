// Checks that citizen-table.html shows the same total as the cards on citizen.html
// for every official. Run: node test-citizen-table-totals.mjs   (no dependencies)
import fs from 'fs';
const src = f => [...fs.readFileSync(f, 'utf8').matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).join('\n');
const pick = (s, names) => names.map(n => { const m = s.match(new RegExp('^function ' + n + '\\([\\s\\S]*?^}', 'm')); if (!m) throw new Error('missing ' + n); return m[0]; }).join('\n');
const index = JSON.parse(fs.readFileSync('data/index.json'));
const card = new Function('DATA', 'POINTS_PER_TRUE', 'MAX_PER_TOPIC', 'MAX_TOTAL', 'MAX_GOD_FIRST', 'MAX_AMERICA_FIRST', 'GOV_PILLAR_LABEL', 'GOV_PILLAR_EMOJI', 'MIN_ANSWERED_FOR_DYNAMIC_GRADE', 'MIN_BACKED_FOR_GRADE',
  pick(src('citizen.html'), ['pillarOf', 'pyRound', 'calcCategoryScore', 'calcTotalScore', 'letterGrade', 'backedAnswerCount', 'computeCitizenCardDisplay'])
  + '\nreturn c => computeCitizenCardDisplay(c, calcTotalScore(c.scores, c.profile, c.office_tier)).points;')({ categories: index.categories }, 2, 10, 100, 60, 40, {}, {}, 10, 5);
const table = new Function('DATA', 'POINTS_PER_TRUE', 'MIN_ANSWERED_FOR_DYNAMIC_GRADE', 'MIN_BACKED_FOR_GRADE',
  pick(src('citizen-table.html'), ['pillarOf', 'pyRound', 'calcCatScore', 'calcTotal', 'backedAnswerCount', 'displayTotal'])
  + '\nreturn c => displayTotal(c, calcTotal(c)).points;')({ categories: index.categories }, 2, 10, 5);
let n = 0, bad = 0, zero = 0;
for (const f of fs.readdirSync('data/states')) for (const c of JSON.parse(fs.readFileSync('data/states/' + f)).candidates || []) {
  n++; const a = card(c), b = table(c); if (a !== b && bad++ < 5) console.log(c.slug, 'card', a, 'table', b); if (!b) zero++;
}
console.log(`${n} officials, ${bad} different, ${zero} at zero`);
process.exit(bad ? 1 : 0);
