import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import api from './api'
import { readCart, writeCart } from './cartStore'

const initialDetails = { size: 'M', milk: 'normal', sugar: 'orta', extra_shot: false, quantity: 1 }

export default function ShopDetailEnhanced() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [shop, setShop] = useState(null)
  const [selectedProduct, setSelectedProduct] = useState(null)
  const [details, setDetails] = useState(initialDetails)
  const [cart, setCart] = useState(readCart())

  useEffect(() => { api.get(`/shops/${id}`).then(({ data }) => setShop(data.data)) }, [id])

  const openProduct = product => { setSelectedProduct(product); setDetails(initialDetails) }
  const addToCart = event => {
    event.preventDefault()
    const nextCart = [...cart, { shop, product: selectedProduct, details }]
    writeCart(nextCart); setCart(nextCart)
    setSelectedProduct(null)
  }
  const checkout = () => {
    if (!cart.length) return
    navigate('/cart')
  }

  if (!shop) return <div className="page">Yükleniyor...</div>
  return <div className="page narrow">
    <Link className="back" to="/">← Dükkanlara dön</Link>
    <div className="detail-head"><div><div className="eyebrow">DÜKKAN DETAYI</div><h1>{shop.name}</h1><p className="muted">{shop.address}</p></div><span className="rating">★ {shop.rating}</span></div>
    <div className="hours-card"><b>Çalışma saatleri</b>{shop.opening_hours ? Object.entries(shop.opening_hours).map(([day, hours]) => <span key={day}><strong>{day}</strong>{hours[0]} – {hours[1]}</span>) : <p className="muted">Çalışma saat bilgisi bulunmuyor.</p>}</div>
    <h2>Menü</h2><div className="menu-grid">{shop.menu.map(product => <div className="product-card" key={product.id}><div><h3>{product.name}</h3><p>{product.description}</p><strong>{product.price} TL</strong></div><button className="primary compact" onClick={() => openProduct(product)}>Sepete ekle</button></div>)}</div>
    {cart.length > 0 && <div className="cart-bar"><span>{cart.length} ürün sepette</span><button className="primary compact" onClick={checkout}>Siparişi tamamla</button></div>}
    {selectedProduct && <div className="modal-backdrop" onMouseDown={event => event.target === event.currentTarget && setSelectedProduct(null)}><form className="order-modal" onSubmit={addToCart}><button type="button" className="modal-close" onClick={() => setSelectedProduct(null)}>×</button><div className="eyebrow">SİPARİŞ DETAYI</div><h2>{selectedProduct.name}</h2><p className="muted">Tercihlerini belirle</p><div className="option-grid"><label>Boyut<select value={details.size} onChange={e => setDetails({ ...details, size: e.target.value })}><option value="S">S</option><option value="M">M</option><option value="L">L</option></select></label><label>Süt<select value={details.milk} onChange={e => setDetails({ ...details, milk: e.target.value })}><option>normal</option><option>yulaf</option><option>badem</option><option>laktozsuz</option><option>sütsüz</option></select></label><label>Şeker<select value={details.sugar} onChange={e => setDetails({ ...details, sugar: e.target.value })}><option>az</option><option>orta</option><option>bol</option><option>şekersiz</option></select></label><label>Adet<input type="number" min="1" max="10" value={details.quantity} onChange={e => setDetails({ ...details, quantity: Number(e.target.value) })} /></label></div><label className="check-row"><input type="checkbox" checked={details.extra_shot} onChange={e => setDetails({ ...details, extra_shot: e.target.checked })} /> Ekstra shot</label><button className="primary" type="submit">Sepete ekle</button></form></div>}
  </div>
}
