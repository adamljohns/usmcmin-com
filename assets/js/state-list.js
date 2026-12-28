/* loadStateList('VA') -> Promise of { meta, candidates }, the officials of one state.
 *
 * Downloads data/lists/<st>.json, the small copy build-data.py writes beside
 * data/states/<st>.json (about 3% of its size), and puts each record back into the
 * shape the pages already read: scores as arrays, profile.score_adjustments, and so on.
 * Used by the list, table, find-my-reps, compare, petition, state and map pages.
 *
 * If the small file is missing or its format is not the one below, it loads the full
 * state file instead. The full file has every field; the small one only those in
 * build_list_record() in build-data.py, so add a field there before a page reads it.
 * backed_count, own_count and claim_count stand in for the citations themselves.
 * test-state-lists.py checks both sides against every record. 2026-12-28.
 */
(function () {
  var FORMAT = 1;
  var ANSWER = { '1': true, '0': false, '-': null, n: 'N/A' };

  function getJson(url, options) {
    return fetch(url, options).then(function (r) {
      if (r.ok) return r.json();
      var err = new Error('HTTP ' + r.status + ' ' + url);
      err.status = r.status;
      throw err;
    });
  }

  function expand(data) {
    if (!data || !data.meta || data.meta.format !== FORMAT) throw new Error('unexpected list format');
    var categories = data.meta.categories;
    data.candidates.forEach(function (c) {
      var scores = {};
      (c.scores || '').split('.').forEach(function (cell, i) {
        if (cell) scores[categories[i]] = cell.split('').map(function (a) { return ANSWER[a]; });
      });
      c.scores = scores;
      c.state = c.state || data.meta.state;
      if (c.party === undefined) c.party = null;
      c.backed_count = c.backed_count || 0;
      c.own_count = c.own_count || 0;
      c.claim_count = c.claim_count || 0;
      c.church_affiliation = c.church;
      c.profile = {
        score_adjustments: c.adj ? { total: { delta: c.adj } } : {},
        candidacy: { race_id: c.race_id, is_incumbent: !!c.incumbent },
        contact_form: c.contact,
        phone: c.phone
      };
    });
    return data;
  }

  window.loadStateList = function (state, options) {
    var file = String(state).toLowerCase() + '.json';
    return getJson('/data/lists/' + file, options).then(expand).catch(function () {
      return getJson('/data/states/' + file, options);
    });
  };
  window.loadStateList.expand = expand; // for test-state-lists.py
})();
