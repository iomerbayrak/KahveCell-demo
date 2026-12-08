import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import api from './api'

const categories = { espresso: 'Espresso Bazlı', filtre: 'Filtre Kahveler', soguk: 'Soğuk İçecekler', diger: 'Diğer' }
function categoryFor(product) { const value = `${product.category} ${product.name}`.toLocaleLowerCase('tr-TR'); if (value.includes('espresso') || value.includes('latte') || value.includes('cappuccino') || value.includes('americano')) return 'espresso'; if (value.includes('filtre') || value.includes('v60')) return 'filtre'; if (value.includes('soğuk') || value.includes('cold') || value.includes('frappe')) return 'soguk'; return 'diger' }

export default function ShopDetailPage() {
  const { id } = useParams(); const [shop, setShop] = useState(null)
  useEffect(() => { api.get(`/shops/${id}`).then(({ data }) => setShop(data.data)) }, [id])
  const grouped = useMemo(() => shop?.menu.reduce((groups, product) => { const key = categoryFor(product); (groups[key] ||= []).push(product); return groups }, {}) || {}, [shop])
  if (!shop) return <div className="page">Yükleniyor...</div>
  return <div className="page narrow shop-detail-page"><Link className="back" to="/">← Dükkanlara dön</Link><div className="detail-head"><div><div className="eyebrow">DÜKKAN DETAYI</div><h1>{shop.name}</h1><p className="muted">{shop.address}</p></div><span className="rating">★ {shop.rating}</span></div><div className="detail-facts"><span>★ {shop.rating} puan</span><span>{shop.distance_km ? `${shop.distance_km} km` : 'Ankara'}</span><span className={shop.is_open ? 'open' : 'closed'}>{shop.is_open ? 'Açık' : 'Kapalı'}</span></div><div className="hours-card"><b>Çalışma saatleri</b>{shop.opening_hours ? Object.entries(shop.opening_hours).map(([day, hours]) => <span key={day}><strong>{day}</strong>{hours[0]} – {hours[1]}</span>) : <p className="muted">Çalışma saat bilgisi bulunmuyor.</p>}</div>{Object.entries(categories).map(([key, title]) => grouped[key]?.length ? <section className="menu-category" key={key}><h2>{title}</h2><div className="menu-grid">{grouped[key].map(product => <div className="product-card" key={product.id}><div><h3>{product.name}</h3><p>{product.description}</p><strong>{product.price} TL</strong></div><Link className="primary compact" to={`/order/${shop.id}/${product.id}`} state={{ shop, product }}>Sipariş Ver</Link></div>)}</div></section> : null)}</div>
}
