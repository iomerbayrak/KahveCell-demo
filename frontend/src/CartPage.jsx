import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api from './api'
import { cartTotal, clearCart, readCart } from './cartStore'

export default function CartPage() {
  const navigate = useNavigate(); const [items, setItems] = useState(readCart()); const [error, setError] = useState(''); const total = cartTotal(items)
  const empty = () => { clearCart(); setItems([]) }
  const checkout = async () => {
    setError('')
    try {
      const shop = items[0].shop
      const { data } = await api.post('/orders', { shop_id: shop.id, items: items.map(item => ({ product_id: item.product.id, quantity: item.details.quantity, size: item.details.size, sugar: item.details.sugar, milk: item.details.milk, extra_shot: item.details.extra_shot })) })
      empty(); navigate(`/qr/${data.data.order.id}`, { state: { order: data.data.order, summary: { items, total, count: items.reduce((sum, item) => sum + item.details.quantity, 0) } } })
    } catch (err) { setError(err.response?.data?.detail || 'Sipariş oluşturulamadı.') }
  }
  return <div className="page narrow"><div className="eyebrow">SEPETİM</div><h1>Siparişini kontrol et.</h1>{!items.length ? <div className="empty"><p>Sepetinde henüz ürün yok.</p><Link className="primary compact" to="/">Dükkanları keşfet</Link></div> : <><div className="cart-items">{items.map((item, index) => <div className="cart-item" key={`${item.product.id}-${index}`}><div><b>{item.product.name}</b><span>{item.shop.name} · {item.details.size} · {item.details.milk} süt · {item.details.sugar} şeker{item.details.extra_shot && ' · ekstra shot'}</span><small>{item.details.quantity} adet</small></div><strong>{(item.product.price * item.details.quantity).toFixed(2)} TL</strong></div>)}</div><div className="cart-total"><span>Toplam</span><strong>{total.toFixed(2)} TL</strong></div>{error && <div className="error">{error}</div>}<div className="cart-actions"><button className="secondary" onClick={empty}>Sepeti temizle</button><button className="primary" onClick={checkout}>Sepeti onayla</button></div></>}</div>
}
