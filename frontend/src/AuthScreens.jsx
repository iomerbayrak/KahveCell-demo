import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api, { setToken } from './api'

function AuthCard({ children, title, subtitle, footer }) {
  return <section className="auth-card auth-screen"><div className="auth-mark">â˜•</div><div className="eyebrow">KAHVECELL</div><h1>{title}</h1><p className="muted">{subtitle}</p>{children}<p className="switch">{footer}</p></section>
}

export function LoginScreen() {
  const navigate = useNavigate(); const [phone, setPhone] = useState(''); const [password, setPassword] = useState(''); const [error, setError] = useState('')
  const submit = async event => { event.preventDefault(); setError(''); try { const { data } = await api.post('/auth/login', { phone_number: phone, password }); setToken(data.access_token); navigate(data.user?.role === 'SHOP_OWNER' || data.user?.role === 'ADMIN' ? '/owner/orders' : '/', { replace: true }) } catch (err) { setError(err.response?.data?.detail || 'GiriÅŸ yapÄ±lamadÄ±.') } }
  return <AuthCard title="Tekrar hoÅŸ geldin" subtitle="Kahve molana kaldÄ±ÄŸÄ±n yerden devam et." footer={<>HesabÄ±n yok mu? <Link to="/register">KayÄ±t ol</Link></>}><form onSubmit={submit}><label>Telefon numarasÄ±<input type="tel" placeholder="05551112233" value={phone} onChange={e => setPhone(e.target.value)} required /></label><label>Åifre<input type="password" placeholder="Åifren" value={password} onChange={e => setPassword(e.target.value)} required /></label>{error && <div className="error">{error}</div>}<button className="primary" type="submit">GiriÅŸ yap</button></form></AuthCard>
}

export function RegisterScreen() {
  const navigate = useNavigate(); const [step, setStep] = useState(1); const [form, setForm] = useState({ phone_number: '', full_name: '', password: '', otp: '' }); const [error, setError] = useState('')
  const submit = async event => { event.preventDefault(); setError(''); try { if (step === 1) { await api.post('/auth/register', { phone_number: form.phone_number, full_name: form.full_name, password: form.password }); setStep(2) } else { const { data } = await api.post('/auth/verify-otp', form); setToken(data.access_token); navigate(data.user?.role === 'SHOP_OWNER' || data.user?.role === 'ADMIN' ? '/owner/orders' : '/', { replace: true }) } } catch (err) { setError(err.response?.data?.detail || 'KayÄ±t tamamlanamadÄ±.') } }
  return <AuthCard title={step === 1 ? 'Hesap oluÅŸtur' : 'Telefonunu doÄŸrula'} subtitle={step === 1 ? 'Kahve dÃ¼nyasÄ±na katÄ±lmak iÃ§in bilgilerini gir.' : 'Telefonuna gelen 4 haneli kodu gir.'} footer={step === 1 ? <>Zaten hesabÄ±n var mÄ±? <Link to="/login">GiriÅŸ yap</Link></> : <span>NumaranÄ± mÄ± deÄŸiÅŸtirdin? <button className="inline-button" onClick={() => setStep(1)}>Geri dÃ¶n</button></span>}><form onSubmit={submit}>{step === 1 ? <><label>Telefon numarasÄ±<input type="tel" placeholder="05551112233" value={form.phone_number} onChange={e => setForm({ ...form, phone_number: e.target.value })} required /></label><label>Ad soyad<input placeholder="Ad Soyad" value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} required /></label><label>Åifre<input type="password" placeholder="En az 6 karakter" minLength="6" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} required /></label></> : <><label>SMS doÄŸrulama kodu<input className="otp-input" inputMode="numeric" maxLength="4" placeholder="1234" value={form.otp} onChange={e => setForm({ ...form, otp: e.target.value })} required /></label><div className="otp-note">Demo kullanÄ±mÄ±nda doÄŸrulama kodu her zaman <b>1234</b>.</div></>}{error && <div className="error">{error}</div>}<button className="primary" type="submit">{step === 1 ? 'SMS kodu gÃ¶nder' : 'KayÄ±t ol ve devam et'}</button></form></AuthCard>
}

