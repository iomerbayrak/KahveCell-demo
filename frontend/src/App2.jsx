import { useEffect, useState } from 'react'
import { Link, Navigate, NavLink, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom'
import { MapContainer, Marker, Popup, TileLayer } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import api, { setToken } from './api'
import ShopDetailPage from './ShopDetailEnhanced'
import CartPage from './CartPage'
import { LoginScreen, RegisterScreen } from './AuthScreens'
import HomeEnhanced from './HomeEnhanced'
import OrderPageEnhanced from './OrderPageEnhanced'
import QrPageEnhanced from './QrPageEnhanced'
import HistoryPage from './HistoryPage'
import SubscriptionPage from './SubscriptionPage'
import OwnerOrdersPage from './OwnerOrdersPage'
import './AppNew.css'

const KIZILAY = [39.9194, 32.8538]

function Layout({ children }) {
  const navigate = useNavigate(); const location = useLocation(); const [user, setUser] = useState(null)
  useEffect(() => {
    let active = true
    const token = localStorage.getItem('kahvecell_access_token')
    if (!token) { setUser(null); return () => { active = false } }
    api.get('/auth/me').then(({ data }) => { if (active) setUser(data) }).catch(() => { if (active) setUser(null) })
    return () => { active = false }
  }, [location.pathname])
  const logout = () => { setToken(null); setUser(null); navigate('/login', { replace: true }) }
  return <><header className="topbar"><Link className="brand" to="/">KahveCell</Link><nav>{user ? <><NavLink to="/">Keşfet</NavLink>{(user.role === 'SHOP_OWNER' || user.role === 'ADMIN') && <NavLink to="/owner/orders">Sipariş Yönetimi</NavLink>}<NavLink to="/cart">Sepetim</NavLink><NavLink to="/subscriptions">Abonelik</NavLink><NavLink to="/history">Geçmiş</NavLink><button className="link-button" onClick={logout}>Çıkış</button></> : <><NavLink to="/login">Giriş</NavLink><NavLink to="/register">Kayıt</NavLink></>}</nav></header><main>{children}</main></>
}

function RequireAuth({ children }) {
  return localStorage.getItem('kahvecell_access_token') ? children : <Navigate to="/login" replace />
}

function RequireOwner({ children }) {
  const location = useLocation(); const [role, setRole] = useState(null)
  useEffect(() => { api.get('/auth/me').then(({ data }) => setRole(data.role)).catch(() => setRole('')) }, [location.pathname])
  if (role === null) return <div className="page">Yükleniyor...</div>
  return role === 'SHOP_OWNER' || role === 'ADMIN' ? children : <Navigate to="/" replace />
}

function Auth({ register = false }) {
  const navigate = useNavigate(); const [form, setForm] = useState({ phone_number: '', full_name: '', otp: '' }); const [step, setStep] = useState(1); const [error, setError] = useState('')
  const submit = async e => { e.preventDefault(); setError(''); try { if (step === 1) { await api.post('/auth/register', { phone_number: form.phone_number, full_name: register ? form.full_name : undefined }); setStep(2) } else { const { data } = await api.post('/auth/verify-otp', form); setToken(data.access_token); navigate('/') } } catch (err) { setError(err.response?.data?.detail || 'İşlem tamamlanamadı.') } }
  return <section className="auth-card"><div className="eyebrow">KAHVECELL</div><h1>{register ? 'Hesap oluştur' : 'Tekrar hoş geldin'}</h1><p className="muted">GSM numaranla hızlıca devam et.</p><form onSubmit={submit}>{register && step === 1 && <label>Ad soyad<input required value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} /></label>}<label>GSM numarası<input required placeholder="05551112233" value={form.phone_number} onChange={e => setForm({ ...form, phone_number: e.target.value })} /></label>{step === 2 && <label>SMS kodu<input required maxLength="4" placeholder="1234" value={form.otp} onChange={e => setForm({ ...form, otp: e.target.value })} /></label>}{error && <div className="error">{error}</div>}<button className="primary">{step === 1 ? 'SMS kodu gönder' : 'Giriş yap'}</button></form>{step === 2 && <p className="hint">Demo kodu: <b>1234</b></p>}<p className="switch">{register ? <><Link to="/login">Giriş yap</Link></> : <><Link to="/register">Kayıt ol</Link></>}</p></section>
}

function Home() {
  const [shops, setShops] = useState([]); const [q, setQ] = useState(''); const [nearby, setNearby] = useState(false)
  const load = () => api.get('/shops', { params: nearby ? { q: q || undefined, lat: KIZILAY[0], lng: KIZILAY[1], radius_km: 10 } : { q: q || undefined } }).then(({ data }) => setShops(data.data.items))
  useEffect(() => { load() }, [nearby]); return <div className="page"><div className="hero-row"><div><div className="eyebrow">BUGÜN NE İÇERSİN?</div><h1>Yakınındaki kahveyi keşfet.</h1><p className="muted">Ankara’daki anlaşmalı dükkanlardan seç ve sipariş ver.</p></div><Link className="primary compact" to="/subscriptions">Paketleri gör</Link></div><div className="toolbar"><input placeholder="Dükkan veya adres ara" value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => e.key === 'Enter' && load()} /><button className="secondary" onClick={() => setNearby(!nearby)}>Kızılay’a göre sırala</button><button className="secondary" onClick={load}>Ara</button></div><div className="content-grid"><div><div className="section-title"><h2>Dükkanlar</h2><span>{shops.length} sonuç</span></div>{shops.map(shop => <Link className="shop-card" to={`/shops/${shop.id}`} key={shop.id}><span className="shop-icon">☕</span><div><h3>{shop.name}</h3><p>{shop.address}</p><small>★ {shop.rating} · {shop.is_open ? 'Açık' : 'Kapalı'}{shop.distance_km !== undefined && ` · ${shop.distance_km} km`}</small></div></Link>)}</div><MapContainer center={KIZILAY} zoom={13} className="map"><TileLayer attribution="&copy; OpenStreetMap" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />{shops.map(s => <Marker key={s.id} position={[s.latitude, s.longitude]}><Popup><Link to={`/shops/${s.id}`}>{s.name}</Link></Popup></Marker>)}</MapContainer></div></div>
}

function ShopDetail() { const { id } = useParams(); const [shop, setShop] = useState(); useEffect(() => { api.get(`/shops/${id}`).then(({ data }) => setShop(data.data)) }, [id]); if (!shop) return <div className="page">Yükleniyor...</div>; return <div className="page narrow"><Link className="back" to="/">← Dükkanlara dön</Link><div className="detail-head"><div><div className="eyebrow">DÜKKAN DETAYI</div><h1>{shop.name}</h1><p className="muted">{shop.address}</p></div><span className="rating">★ {shop.rating}</span></div><h2>Menü</h2><div className="menu-grid">{shop.menu.map(p => <div className="product-card" key={p.id}><div><h3>{p.name}</h3><p>{p.description}</p><strong>{p.price} TL</strong></div><Link className="primary compact" to={`/order/${shop.id}/${p.id}`} state={{ shop, product: p }}>Seç</Link></div>)}</div></div> }

function OrderPage() { const { shopId, productId } = useParams(); const { state } = useLocation(); const navigate = useNavigate(); const [shop, setShop] = useState(state?.shop); const product = state?.product; const [form, setForm] = useState({ size: state?.orderDetails?.size || 'M', sugar: state?.orderDetails?.sugar || 'orta', milk: state?.orderDetails?.milk || 'normal', extra_shot: state?.orderDetails?.extra_shot ? 1 : 0, notes: '', quantity: state?.orderDetails?.quantity || 1 }); const [error, setError] = useState(''); useEffect(() => { if (!shop) api.get(`/shops/${shopId}`).then(({ data }) => setShop(data.data)) }, [shop, shopId]); if (!shop || !product) return <div className="page">Ürün yükleniyor...</div>; const submit = async e => { e.preventDefault(); try { const { data } = await api.post('/orders', { shop_id: shopId, product_id: productId, ...form, extra_shot: Number(form.extra_shot) }); navigate(`/qr/${data.data.order.id}`, { state: { order: data.data.order } }) } catch (err) { setError(err.response?.data?.detail || 'Sipariş verilemedi.') } }; return <div className="page narrow"><Link className="back" to={`/shops/${shopId}`}>← Menüye dön</Link><div className="order-summary"><span className="shop-icon">☕</span><div><h1>{product.name}</h1><p className="muted">{shop.name} · {product.price} TL</p></div></div><form className="form-card" onSubmit={submit}><label>Boyut<select value={form.size} onChange={e => setForm({ ...form, size: e.target.value })}><option>S</option><option>M</option><option>L</option></select></label><label>Şeker<input value={form.sugar} onChange={e => setForm({ ...form, sugar: e.target.value })} /></label><label>Süt<input value={form.milk} onChange={e => setForm({ ...form, milk: e.target.value })} /></label><label>Ek shot<select value={form.extra_shot} onChange={e => setForm({ ...form, extra_shot: e.target.value })}><option value="0">Yok</option><option value="1">1</option><option value="2">2</option></select></label><label>Not<textarea value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} /></label>{error && <div className="error">{error}</div>}<button className="primary">Siparişi oluştur</button></form></div> }

function QrPage() { const { id } = useParams(); const { state } = useLocation(); const summary = state?.summary; const [order, setOrder] = useState(state?.order); useEffect(() => { if (!order) api.get(`/orders/${id}`).then(({ data }) => setOrder(data.data)) }, [id, order]); if (!order) return <div className="page">QR yükleniyor...</div>; return <div className="page narrow center"><div className="eyebrow">SİPARİŞİN HAZIR</div><h1>QR kodunu göster</h1><p className="muted">{order.shop_name} · {order.product_name}</p><div className="qr-placeholder">{order.qr_image ? <img className="qr-image" src={order.qr_image} alt="Sipariş QR kodu" /> : <><span>QR</span><small>{order.id.slice(0, 8)}</small></>}</div><span className="status">{order.status}</span>{summary && <div className="qr-summary"><b>Sipariş detayı</b>{summary.items.map((item, index) => <span key={index}>{item.details.quantity}× {item.product.name} · {(item.product.price * item.details.quantity).toFixed(2)} TL</span>)}<strong>Toplam: {summary.total.toFixed(2)} TL</strong></div>}<p className="qr-hint">Bu QR kod dükkanda okutulacak.</p><Link className="secondary" to="/history">Tüm siparişlerime geç</Link></div> }

function History() { const [orders, setOrders] = useState([]); useEffect(() => { api.get('/orders/history').then(({ data }) => setOrders(data.data)) }, []); return <div className="page narrow"><div className="eyebrow">HESABIM</div><h1>Sipariş geçmişi</h1>{orders.length ? orders.map(o => <Link className="history-row" to={`/qr/${o.id}`} state={{ order: o }} key={o.id}><div><b>{o.product_name}</b><span>{o.shop_name}</span></div><span className="status">{o.status}</span></Link>) : <div className="empty">Henüz siparişin yok.</div>}</div> }

function Subscriptions() { const [plans, setPlans] = useState([]); const [current, setCurrent] = useState(); const [card, setCard] = useState('4242-4242-4242-4242'); const [error, setError] = useState(''); const load = () => { api.get('/subscriptions/plans').then(({ data }) => setPlans(data.data)); api.get('/subscriptions/me').then(({ data }) => setCurrent(data.data)) }; useEffect(() => { load() }, []); const buy = async p => { try { const body = { plan_type: p.plan_type, card_token: card }; if (current) await api.patch('/subscriptions/me', body); else await api.post('/subscriptions', body); load() } catch (e) { setError(e.response?.data?.detail || 'Ödeme başarısız.') } }; return <div className="page narrow"><div className="eyebrow">KAHVE ABONELİŞİ</div><h1>Sana uygun paketi seç.</h1>{current && <div className="current-plan"><b>Aktif: {current.plan_name}</b><span>{current.remaining_credits === -1 ? 'Sınırsız' : `${current.remaining_credits} kahve hakkı`}</span></div>}<label className="card-input">Demo kart numarası<input value={card} onChange={e => setCard(e.target.value)} /></label>{error && <div className="error">{error}</div>}<div className="plans">{plans.map(p => <div className="plan-card" key={p.plan_type}><h2>{p.name}</h2><strong>{p.price} TL</strong><p>{p.credits === -1 ? 'Sınırsız kahve' : `${p.credits} kahve / ay`}</p><button className="primary" onClick={() => buy(p)}>{current ? 'Paketi değiştir' : 'Başlat'}</button></div>)}</div></div> }

export default function App() { return <Layout><Routes><Route path="/" element={<RequireAuth><HomeEnhanced /></RequireAuth>} /><Route path="/login" element={<LoginScreen />} /><Route path="/register" element={<RegisterScreen />} /><Route path="/shops/:id" element={<ShopDetailPage />} /><Route path="/cart" element={<RequireAuth><CartPage /></RequireAuth>} /><Route path="/order/:shopId/:productId" element={<RequireAuth><OrderPageEnhanced /></RequireAuth>} /><Route path="/qr/:id" element={<RequireAuth><QrPageEnhanced /></RequireAuth>} /><Route path="/history" element={<RequireAuth><HistoryPage /></RequireAuth>} /><Route path="/subscriptions" element={<RequireAuth><SubscriptionPage /></RequireAuth>} /><Route path="/owner/orders" element={<RequireOwner><OwnerOrdersPage /></RequireOwner>} /></Routes></Layout> }






