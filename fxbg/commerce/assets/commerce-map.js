/* Christ-Centered Commerce — shared clustered map (Leaflet + markercluster).
 * Used by index.html (hub) and directory.html (follows the filters).
 * Rows use the directory-index.json short keys: n name, s slug, o band, y lat, x lng.
 */
(function () {
  const BAND_COLOR = { green: '#4CAF50', yellow: '#FFC107', red: '#f44336', black: '#555', gray: '#888' };
  const BAND_RANK = { green: 0, yellow: 1, red: 2, black: 3, gray: 4 };
  const BAND_LABEL = { green: 'Recommended', yellow: 'Caution', red: 'Not recommended', black: 'Avoid', gray: 'Unrated' };
  const esc = s => String(s ?? '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));

  // Cluster color = best band inside it, so a cluster holding one green business shows green.
  function clusterIcon(cluster) {
    let best = 'gray';
    let rated = 0;
    cluster.getAllChildMarkers().forEach(m => {
      const b = m.options.band || 'gray';
      if (b !== 'gray') rated++;
      if (BAND_RANK[b] < BAND_RANK[best]) best = b;
    });
    const n = cluster.getChildCount();
    const size = n < 10 ? 32 : n < 100 ? 40 : 48;
    const c = BAND_COLOR[best];
    const text = best === 'yellow' ? '#222' : '#fff';
    return L.divIcon({
      html: `<div style="width:${size}px;height:${size}px;line-height:${size}px;border-radius:50%;background:${c};color:${text};` +
            `font-weight:700;font-size:${n < 100 ? 13 : 12}px;text-align:center;border:3px solid rgba(255,255,255,.75);` +
            `box-shadow:0 1px 4px rgba(0,0,0,.45)" title="${n} businesses · ${rated} rated">${n}</div>`,
      className: 'ccc-cluster',
      iconSize: [size, size]
    });
  }

  window.CommerceMap = function (elId, opts) {
    opts = opts || {};
    const el = document.getElementById(elId);
    if (!el || !window.L || !L.markerClusterGroup) return null;
    const map = L.map(el, { scrollWheelZoom: false }).setView([38.3032, -77.4605], 11);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors', maxZoom: 19
    }).addTo(map);
    const group = L.markerClusterGroup({
      chunkedLoading: true,
      showCoverageOnHover: false,
      spiderfyOnMaxZoom: true,
      maxClusterRadius: 50,
      iconCreateFunction: clusterIcon
    });
    map.addLayer(group);

    // Legend
    const legend = L.control({ position: 'bottomleft' });
    legend.onAdd = function () {
      const d = L.DomUtil.create('div');
      d.style.cssText = 'background:rgba(20,20,20,.85);color:#eee;padding:6px 8px;border-radius:6px;font-size:11px;line-height:1.6';
      d.innerHTML = ['green', 'yellow', 'red', 'gray'].map(b =>
        `<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${BAND_COLOR[b]};margin-right:5px;vertical-align:middle"></span>${BAND_LABEL[b]}`
      ).join('<br>') + '<br><span style="opacity:.75">Circle color = best rating inside</span>';
      return d;
    };
    if (opts.legend !== false) legend.addTo(map);

    function update(rows, fit) {
      group.clearLayers();
      const markers = [];
      const pts = [];
      rows.forEach(b => {
        if (b.y == null || b.x == null) return;
        const band = b.o || 'gray';
        const c = BAND_COLOR[band] || BAND_COLOR.gray;
        const rated = band !== 'gray';
        const m = L.circleMarker([b.y, b.x], {
          band: band,
          radius: rated ? 9 : 6,
          color: rated ? '#fff' : c,
          fillColor: c,
          fillOpacity: rated ? 0.95 : 0.6,
          weight: rated ? 2 : 1
        }).bindPopup(`<strong>${esc(b.n)}</strong><br/>${esc(BAND_LABEL[band] || band)} · ` +
                     `<a href="business/${encodeURIComponent(b.s)}.html">details</a>`);
        markers.push(m);
        pts.push([b.y, b.x]);
      });
      group.addLayers(markers);
      if (fit !== false && pts.length) map.fitBounds(pts, { padding: [24, 24], maxZoom: 14 });
      return pts.length;
    }
    return { map, update };
  };
})();
