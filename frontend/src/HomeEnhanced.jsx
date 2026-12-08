import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { divIcon } from 'leaflet'
import { MapContainer, Marker, Popup, TileLayer, useMap } from 'react-leaflet'
import api from './api'

const KIZILAY = { lat: 39.9194, lng: 32.8538 }

function Recenter({ center }) {
  const map = useMap()
  useEffect(() => { map.setView([center.lat, center.lng], 13) }, [center, map])
  return null
}

const shopIcon = divIcon({ className: 'shop-marker', html: '<span>☕</span>', iconSize: [34, 34], iconAnchor: [17, 17] })
const userIcon = divIcon({ className: 'user-marker', html: '<span></span>', iconSize: [20, 20], iconAnchor: [10, 10] })

export default function HomeEnhanced() {
  const [shops, setShops] = useState([]); const [query, setQuery] = useState(''); const [center, setCenter] = useState(KIZILAY); const [locationNote, setLocationNote] = useState('Kızılay varsayılan konum olarak kullanılıyor.'); const [loading, setLoading] = useState(true)
  useEffect(() => {
    if (!navigator.geolocation) { setLoading(false); return }
    navigator.geolocation.getCurrentPosition(position => { setCenter({ lat: position.coords.latitude, lng: position.coords.longitude }); setLocationNote('Konumuna göre dükkânlar gösteriliyor.') }, () => setLoading(false), { enableHighAccuracy: true, timeout: 8000 })
  }, [])
  useEffect(() => {
    let active = true; setLoading(true)
    api.get('/shops', { params: { lat: center.lat, lng: center.lng, radius_km: 100, q: query || undefined } }).then(({ data }) => { if (active) setShops(data.data.items) }).catch(() => { if (active) setShops([]) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [center, query])
  const filtered = useMemo(() => { const normalized = query.trim().toLocaleLowerCase('tr-TR'); return normalized ? shops.filter(shop => `${shop.name} ${shop.address}`.toLocaleLowerCase('tr-TR').includes(normalized)) : shops }, [shops, query])
  return <div className="home-page"><div className="home-heading"><div><div className="eyebrow">KAHVE MOLAN YAKINDA</div><h1>Dükkanları keşfet.</h1><p className="muted">{locationNote}</p></div><div className="location-badge">⌖ {center.lat.toFixed(4)}, {center.lng.toFixed(4)}</div></div><div className="home-layout"><section className="shop-panel"><div className="search-wrap"><input aria-label="Dükkan ara" placeholder="Dükkan veya adres ara..." value={query} onChange={event => setQuery(event.target.value)} /><span>⌕</span></div><div className="panel-title"><h2>Yakındaki dükkanlar</h2><span>{filtered.length} sonuç</span></div>{loading ? <div className="empty">Dükkanlar yükleniyor...</div> : filtered.length ? filtered.map(shop => <article className="shop-list-card" key={shop.id}><div className="shop-list-icon">☕</div><div className="shop-list-content"><h3>{shop.name}</h3><p>{shop.address}</p><div className="shop-meta"><span>★ {shop.rating}</span>{shop.distance_km !== undefined && <span>{shop.distance_km} km</span>}<span className={shop.is_open ? 'open' : 'closed'}>{shop.is_open ? 'Açık' : 'Kapalı'}</span></div><Link className="secondary compact" to={`/shops/${shop.id}`}>Menüyü Gör</Link></div></article>) : <div className="empty">Aramanızla eşleşen dükkan bulunamadı.</div>}</section><section className="map-panel"><MapContainer center={[center.lat, center.lng]} zoom={13} className="home-map"><Recenter center={center} /><TileLayer attribution="&copy; OpenStreetMap" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />{filtered.map(shop => <Marker icon={shopIcon} key={shop.id} position={[shop.latitude, shop.longitude]}><Popup><div className="map-popup"><b>{shop.name}</b><span>{shop.address}</span><Link to={`/shops/${shop.id}`}>Menüyü Gör →</Link></div></Popup></Marker>)}<Marker icon={userIcon} position={[center.lat, center.lng]}><Popup>{locationNote}</Popup></Marker></MapContainer><div className="map-legend"><span className="legend-user" /> Senin konumun <span className="legend-shop" /> Dükkan</div></section></div></div>
}
