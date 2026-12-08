import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from './api'

const labels = { created: 'Bekliyor', pending: 'Bekliyor', accepted: 'Kabul Edildi', preparing: 'Hazırlanıyor', ready: 'Hazır', delivered: 'Teslim Edildi' }
function date(value) { return new Date(value).toLocaleString('tr-TR', { dateStyle: 'medium', timeStyle: 'short' }) }
export default function HistoryPage() {
  const [orders, setOrders] = useState([]); const [error, setError] = useState('')
  useEffect(() => { api.get('/orders/history').then(({ data }) => setOrders([...data.data].sort((a, b) => new Date(b.created_at) - new Date(a.created_at)))).catch(() => setError('Sipariş geçmişi alınamadı.')) }, [])
  return <div className="page narrow"><div className="eyebrow">HESABIM</div><h1>Sipariş geçmişi</h1>{error && <div className="error">{error}</div>}{orders.length ? <div className="history-list">{orders.map(order => <Link className="history-row" to={`/qr/${order.id}`} state={{ order }} key={order.id}><div><b>{date(order.created_at)}</b><span>{order.shop_name}</span><span>{order.items?.length > 1 ? `${order.items.length} ürün` : order.product_name}</span></div><span className="status">{labels[order.status?.toLowerCase()] || order.status}</span></Link>)}</div> : <div className="empty">Henüz siparişin yok.</div>}</div>
}
