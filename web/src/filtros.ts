// Estado de los filtros, su aplicación y su sincronización con la URL (para compartir búsquedas).
import { type Aviso, type Tipo, horasDesde, portales } from './datos'

export type Orden = 'recientes' | 'precio' | '-precio'

export interface Filtros {
  tipo: Tipo | null            // null = ambos
  pmin: number | null
  pmax: number | null
  usd: boolean                 // incluir avisos en dólares (no se comparan con el rango en pesos)
  dorm: number[]               // 0 = mono, 4 = 4 o más
  barrios: string[]
  inmobiliarias: string[]
  dias: number | null          // detectados en los últimos N días
  aprox: boolean               // incluir pines con ubicación aproximada
  sinDato: boolean             // incluir avisos sin precio / dormitorios cuando se filtra por eso
}

export const FILTROS_VACIOS: Filtros = {
  tipo: null, pmin: null, pmax: null, usd: false, dorm: [], barrios: [], inmobiliarias: [],
  dias: null, aprox: true, sinDato: true,
}

export const SIN_BARRIO = 'Sin barrio'

export function cumple(a: Aviso, f: Filtros): boolean {
  if (f.tipo && a.tipo !== f.tipo) return false
  if (a.precision === 'barrio' && !f.aprox) return false
  if (a.moneda === 'USD') {
    if (!f.usd) return false
  } else if (a.precio_num == null) {
    if ((f.pmin || f.pmax) && !f.sinDato) return false
  } else {
    if (f.pmin && a.precio_num < f.pmin) return false
    if (f.pmax && a.precio_num > f.pmax) return false
  }
  if (f.dorm.length) {
    if (a.dormitorios == null) { if (!f.sinDato) return false }
    else if (!f.dorm.includes(Math.min(a.dormitorios, 4))) return false
  }
  if (f.barrios.length && !f.barrios.includes(a.barrio ?? SIN_BARRIO)) return false
  if (f.inmobiliarias.length && !portales(a).some(p => f.inmobiliarias.includes(p))) return false
  if (f.dias && horasDesde(a.primera_vez) > f.dias * 24) return false
  return true
}

export function ordenar(lista: Aviso[], orden: Orden): Aviso[] {
  const precio = (a: Aviso) => (a.moneda !== 'USD' && a.precio_num != null ? a.precio_num : null)
  const copia = [...lista]
  if (orden === 'recientes') return copia.sort((a, b) => (b.primera_vez ?? '').localeCompare(a.primera_vez ?? ''))
  const signo = orden === 'precio' ? 1 : -1
  return copia.sort((a, b) => {
    const pa = precio(a), pb = precio(b)
    if (pa == null) return pb == null ? 0 : 1      // sin precio, siempre al final
    if (pb == null) return -1
    return signo * (pa - pb)
  })
}

export function cantidadActivos(f: Filtros): number {
  return [f.tipo, f.pmin || f.pmax, f.usd, f.dorm.length, f.barrios.length, f.inmobiliarias.length,
    f.dias, !f.aprox, !f.sinDato].filter(Boolean).length
}

// ---------------------------------------------------------------- URL

const num = (v: string | null) => (v && /^\d+$/.test(v) ? Number(v) : null)

export function desdeURL(search: string): { filtros: Filtros; orden: Orden; aviso: string | null } {
  const q = new URLSearchParams(search)
  const lista = (k: string, sep: string) => (q.get(k) ?? '').split(sep).filter(Boolean)
  const tipo = q.get('tipo')
  const orden = q.get('orden')
  return {
    filtros: {
      tipo: tipo === 'departamento' || tipo === 'casa' ? tipo : null,
      pmin: num(q.get('pmin')),
      pmax: num(q.get('pmax')),
      usd: q.get('usd') === '1',
      dorm: lista('dorm', ',').map(Number).filter(n => n >= 0 && n <= 4),
      barrios: lista('barrio', '|'),
      inmobiliarias: lista('inmo', '|'),
      dias: num(q.get('dias')),
      aprox: q.get('aprox') !== '0',
      sinDato: q.get('sindato') !== '0',
    },
    orden: orden === 'precio' || orden === '-precio' ? orden : 'recientes',
    aviso: q.get('aviso'),
  }
}

export function aURL(f: Filtros, orden: Orden, aviso: string | null): string {
  const q = new URLSearchParams()
  if (f.tipo) q.set('tipo', f.tipo)
  if (f.pmin) q.set('pmin', String(f.pmin))
  if (f.pmax) q.set('pmax', String(f.pmax))
  if (f.usd) q.set('usd', '1')
  if (f.dorm.length) q.set('dorm', [...f.dorm].sort().join(','))
  if (f.barrios.length) q.set('barrio', f.barrios.join('|'))
  if (f.inmobiliarias.length) q.set('inmo', f.inmobiliarias.join('|'))
  if (f.dias) q.set('dias', String(f.dias))
  if (!f.aprox) q.set('aprox', '0')
  if (!f.sinDato) q.set('sindato', '0')
  if (orden !== 'recientes') q.set('orden', orden)
  if (aviso) q.set('aviso', aviso)
  const s = q.toString()
  return s ? `?${s}` : location.pathname
}
