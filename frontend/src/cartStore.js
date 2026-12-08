const KEY = 'kahvecell_cart'

export function readCart() {
  try { return JSON.parse(localStorage.getItem(KEY) || '[]') } catch { return [] }
}

export function writeCart(items) { localStorage.setItem(KEY, JSON.stringify(items)); return items }
export function clearCart() { localStorage.removeItem(KEY) }
export function cartTotal(items) { return items.reduce((sum, item) => sum + item.product.price * item.details.quantity, 0) }
