import { useEffect, useRef } from 'react'
import L from 'leaflet'
import land from '../assets/land.json'

export const ROUTE_COLORS = ['#38bdf8', '#a78bfa', '#34d399', '#fb923c', '#60a5fa', '#f472b6']
export const SELECTED = '#f5a524'
const CONG = { Low: '#2ee6a0', Moderate: '#f5a524', High: '#ff6b60' }
// OpenStreetMap tiles need no API key (CARTO now requires one). Dark theme darkens them with a CSS filter.
const TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
const ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
const pulse = (c) => L.divIcon({ className: '', html: `<div class="tl-pulse" style="--c:${c}"><i></i><b></b></div>`, iconSize: [20, 20], iconAnchor: [10, 10] })
const dot = (c, s = 14) => L.divIcon({ className: '', html: `<div style="width:${s}px;height:${s}px;border-radius:50%;background:${c};border:3px solid #fff;box-shadow:0 0 10px ${c}"></div>`, iconSize: [s, s], iconAnchor: [s / 2, s / 2] })

export default function RouteMap({ data, selected, onSelect, height = 480 }) {
  const el = useRef(null); const map = useRef(null); const layer = useRef(null); const tiles = useRef(null); const bounds = useRef(null); const raf = useRef(0)

  useEffect(() => {
    map.current = L.map(el.current, { worldCopyJump: false, minZoom: 2, zoomControl: false, attributionControl: true }).setView([20, 40], 2)
    L.control.zoom({ position: 'topright' }).addTo(map.current)
    L.control.scale({ position: 'bottomright', imperial: false }).addTo(map.current)
    // built-in world map: always visible, so the map is real even if online tiles are slow or blocked
    map.current.createPane('land').style.zIndex = 150
    ;[-360, 0, 360].forEach((k) => L.geoJSON(land, { pane: 'land', interactive: false, coordsToLatLng: (c) => L.latLng(c[1], c[0] + k), style: { color: '#2f6a82', weight: 0.8, fillColor: '#12354a', fillOpacity: 1 } }).addTo(map.current))
    tiles.current = L.tileLayer(TILE_URL, { attribution: ATTR, maxZoom: 10 }).addTo(map.current)
    layer.current = L.layerGroup().addTo(map.current)
    return () => { cancelAnimationFrame(raf.current); map.current.remove() }
  }, [])

  useEffect(() => {
    const g = layer.current; if (!g || !data) return
    cancelAnimationFrame(raf.current); g.clearLayers(); const all = []
    const order = [...data.routes].sort((a, b) => (a.route_id === selected) - (b.route_id === selected)) // chosen route drawn last, on top
    let chosen = null
    order.forEach((r) => {
      if (!r.lane) return
      const i = data.routes.findIndex((x) => x.route_id === r.route_id); const sel = r.route_id === selected
      const col = sel ? SELECTED : ROUTE_COLORS[i % ROUTE_COLORS.length]
      // soft glow under every line, then the line itself
      L.polyline(r.lane.points, { color: col, weight: sel ? 14 : 8, opacity: sel ? 0.22 : 0.1, lineCap: 'round', interactive: false }).addTo(g)
      const pl = L.polyline(r.lane.points, { color: col, weight: sel ? 4 : 2.5, opacity: sel ? 1 : 0.7, lineCap: 'round', lineJoin: 'round' }).addTo(g)
      pl.bindTooltip(`<b>${r.route_id}</b> · ${r.lane.label} <i>(estimated)</i>`, { sticky: true, className: 'tl-tip' })
      pl.on('click', () => onSelect && onSelect(r.route_id)); pl.on('mouseover', () => !sel && pl.setStyle({ weight: 4, opacity: 1 })); pl.on('mouseout', () => !sel && pl.setStyle({ weight: 2.5, opacity: 0.7 }))
      r.lane.points.forEach((p) => all.push(p))
      if (sel) {
        chosen = r
        // flowing white dashes to show direction of travel
        const flow = L.polyline(r.lane.points, { color: '#fff', weight: 2, opacity: 0.9, interactive: false, className: 'tl-flow' }).addTo(g)
        r.hubs.forEach((h) => {
          const lon = nearestLon(h.lon, r.lane.points); const c = CONG[h.congestion.level] || '#fff'
          L.marker([h.lat, lon], { icon: dot(c, 13) }).addTo(g)
            .bindTooltip(h.name, { direction: 'top', offset: [0, -8], className: 'tl-tip' })
            .bindPopup(`<b style="font-size:.95rem">${h.name}</b><br><span style="color:#7fd6ea">Transshipment stop</span><br>Port busy-ness: <b style="color:${c}">${h.congestion.level}</b> (about ${h.congestion.avg_wait_days} days wait, <i>estimated</i>)<br>Weather: ${r.weather.condition}, waves ${r.weather.wave_height_m} m, storm chance ${r.weather.storm_probability_percent}%`)
        })
      }
    })
    const first = data.routes.find((r) => r.lane)
    if (first) {
      const pts = first.lane.points; const o = pts[0], d = pts[pts.length - 1]
      L.marker(o, { icon: pulse('#2ee6a0'), zIndexOffset: 800 }).addTo(g).bindTooltip(data.origin, { permanent: true, direction: 'top', offset: [0, -12], className: 'tl-port' }).bindPopup(`<b>${data.origin}</b><br>Origin port`)
      L.marker(d, { icon: pulse('#ff6b60'), zIndexOffset: 800 }).addTo(g).bindTooltip(data.destination, { permanent: true, direction: 'top', offset: [0, -12], className: 'tl-port' }).bindPopup(`<b>${data.destination}</b><br>Destination port`)
    }
    if (all.length) { bounds.current = L.latLngBounds(all); map.current.fitBounds(bounds.current, { padding: [50, 50] }) }
    // a small ship marker sails along the chosen route
    if (chosen && !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      const pts = chosen.lane.points; const seg = []; let total = 0
      for (let k = 1; k < pts.length; k++) { const d = Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]); seg.push(d); total += d }
      const ship = L.marker(pts[0], { icon: L.divIcon({ className: '', html: '<div class="tl-ship"></div>', iconSize: [16, 16], iconAnchor: [8, 8] }), interactive: false, zIndexOffset: 700 }).addTo(g)
      const t0 = performance.now(); const DUR = 14000
      const tick = (t) => {
        let d = (((t - t0) % DUR) / DUR) * total; let k = 0
        while (k < seg.length - 1 && d > seg[k]) { d -= seg[k]; k++ }
        const f = seg[k] ? d / seg[k] : 0; ship.setLatLng([pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f])
        raf.current = requestAnimationFrame(tick)
      }
      if (seg.length) raf.current = requestAnimationFrame(tick)
    }
  }, [data, selected])

  const routes = data?.routes || []; const chosen = routes.find((r) => r.route_id === selected)
  return (
    <div className="mapwrap">
      <div className="mapbadge"><span>Voyage</span><b>{data?.origin} → {data?.destination}</b>{chosen && <div>{chosen.route_id} · {chosen.distance_nm.toLocaleString()} nm · {chosen.transit_days} days</div>}</div>
      <div ref={el} className="map" style={{ height }} role="img" aria-label={`Map of routes from ${data?.origin} to ${data?.destination}`} />
      <div className="maplegend">
        <div><i style={{ background: SELECTED }} />Chosen route</div>
        <div><i style={{ background: ROUTE_COLORS[0], opacity: 0.8 }} />Other routes (click to choose)</div>
        <div><em style={{ background: '#2ee6a0' }} />Origin<em style={{ background: '#ff6b60', marginLeft: 8 }} />Destination</div>
        <div><em style={{ background: CONG.Low }} /><em style={{ background: CONG.Moderate }} /><em style={{ background: CONG.High }} />Port congestion</div>
      </div>
      <button type="button" className="mapbtn" style={{ top: 84, bottom: 'auto' }} onClick={() => bounds.current && map.current.fitBounds(bounds.current, { padding: [50, 50] })}>Fit routes</button>
    </div>
  )
}
// shift a marker's longitude to sit on the same "world copy" as the polyline
function nearestLon(lon, pts) { let best = lon, bd = 1e9; for (const p of pts) { for (const k of [-360, 0, 360]) { const d = Math.abs(p[1] - (lon + k)); if (d < bd) { bd = d; best = lon + k } } } return best }
