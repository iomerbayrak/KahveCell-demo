import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import api from './api'

const labels = { created: 'Bekliyor', pending: 'Bekliyor', accepted: 'Kabul Edildi', preparing: 'Hazırlanıyor', ready: 'Hazır', delivered: 'Teslim Edildi' }
const colors = { created: 'status-waiting', pending: 'status-waiting', accepted: 'status-accepted', preparing: 'status-preparing', ready: 'status-ready', delivered: 'status-delivered' }

export default function QrPageEnhanced() {
  const { id } = useParams(); const { state } = useLocation(); const [order, setOrder] = useState(state?.order); const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    const load = () => api.get(`/orders/${id}`).then(({ data }) => { if (active) setOrder(data.data) }).catch(() => { if (active) setError('Sipariş durumu alınamadı.') })
    load(); const timer = setInterval(load, 4000)
    return () => { active = false; clearInterval(timer) }
  }, [id])
  if (!order) return <div className="page center">QR yükleniyor...</div>
  const status = order.status?.toLowerCase() || 'pending'; const delivered = status === 'delivered'
  return <div className={`page narrow center qr-page ${colors[status] || 'status-waiting'}`}>
    <div className="eyebrow">SİPARİŞ TAKİBİ</div>
    {delivered ? <><div className="success-mark">✓</div><h1>Afiyet olsun!</h1><p className="muted">Siparişin teslim edildi.</p></> : <><h1>QR kodunu göster</h1><p className="muted">{order.shop_name} · {order.items?.length > 1 ? `${order.items.length} ürün` : order.product_name}</p><div className="qr-placeholder">{order.qr_image ? <img className="qr-image" src={order.qr_image} alt="Sipariş QR kodu" /> : <span>QR</span>}</div><div className="order-status"><span className="status-dot" />{labels[status] || order.status}</div><p className="qr-hint">Bu QR kod dükkânda okutulacak.</p></>}
    {error && <p className="error">{error}</p>}<Link className="secondary" to="/history">Tüm siparişlerime geç</Link>
  </div>
}
