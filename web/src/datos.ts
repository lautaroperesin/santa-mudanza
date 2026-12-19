// Datos que publica el scraper (main.py:exportar_mapa) y utilidades de formato.

export type Tipo = 'departamento' | 'casa'

export interface Enlace { portal: string; link: string }

export interface Aviso {
  id: string
  titulo: string
  precio: string | null
  precio_num: number | null
  moneda: 'ARS' | 'USD' | null
  tipo: Tipo
  dormitorios: number | null
  barrio: string | null
  direccion: string | null
  primera_vez: string | null
  lat: number
  lng: number
  precision: 'exacta' | 'barrio'
  enlaces: Enlace[]
}

export interface Estado {
  actualizado: string
  avisos_activos: number
  pines: number
  portales: Record<string, { avisos: number; ultimo_ok?: string; al_dia?: boolean }>
}

// En producción los datos frescos salen del repo (los commitea el workflow cada hora), así no hace
// falta redeployar. La copia local en /datos es el respaldo (desarrollo y primer deploy).
const REMOTO = import.meta.env.VITE_DATOS_URL ??
  'https://raw.githubusercontent.com/lautaroperesin/scraping-departamentos/main/docs'
const FUENTES = [REMOTO, '/datos']

async function primeraQueResponda<T>(archivo: string): Promise<T> {
  let error: unknown
  for (const base of FUENTES) {
    try {
      const r = await fetch(`${base}/${archivo}`, { cache: 'no-cache' })
      if (r.ok) return await r.json() as T
      error = new Error(`${r.status} en ${base}`)
    } catch (e) {
      error = e
    }
  }
  throw error
}

const esUrlSegura = (u: string) => /^https?:\/\//i.test(u)

export async function cargarAvisos(): Promise<{ actualizado: string; avisos: Aviso[] }> {
  const d = await primeraQueResponda<{ actualizado: string; propiedades: Aviso[] }>('propiedades.json')
  const avisos = d.propiedades
    .filter(p => Number.isFinite(p.lat) && Number.isFinite(p.lng) && Array.isArray(p.enlaces))
    .map(p => ({
      ...p,
      id: p.id ?? p.enlaces[0]?.link,               // exports viejos no traían id
      titulo: limpiarTitulo(p.titulo ?? ''),
      enlaces: p.enlaces.filter(e => esUrlSegura(e.link)),
    }))
    .filter(p => p.enlaces.length > 0)
  return { actualizado: d.actualizado, avisos }
}

export const cargarEstado = () => primeraQueResponda<Estado>('estado.json')

// ---------------------------------------------------------------- formato

// Relleno que agregan los portales y no le dice nada a quien busca en Santa Fe
const RELLENO: [RegExp, string][] = [
  [/\s*-\s*alquiler\s*-\s*argentina,\s*santa fe\s*-\s*/i, ' en '],  // "Departamento - alquiler - argentina, santa fe - X"
  [/^(se alquila|alquilo|alquiler( de)?)\s+/i, ''],
  [/\ben alquiler\s+en\b/i, 'en'],
  [/,?\s*santa fe( capital)?\s*$/i, ''],
]

/** "SAN JERONIMO 1900 - Cod:123" -> "San Jeronimo 1900" */
export function limpiarTitulo(t: string): string {
  let s = t.replace(/\uFFFD+/g, ' ').replace(/\s*[-–|]?\s*c[oó]d(igo)?\.?\s*:?\s*\d+.*$/i, '').replace(/\s+/g, ' ').trim()
  for (const [patron, reemplazo] of RELLENO) s = s.replace(patron, reemplazo).trim()
  s = s.replace(/[\s\-–·|,.:\uFFFD]+$/u, '').replace(/^[\s\-–·|,.:]+/u, '')
  if (s) s = s[0].toUpperCase() + s.slice(1)
  const letras = s.replace(/[^A-Za-zÁÉÍÓÚÑáéíóúñ]/g, '')
  if (letras.length > 3 && letras === letras.toUpperCase()) {
    s = s.toLowerCase().replace(/(^|[\s(/-])(\p{L})/gu, (_, a, b) => a + b.toUpperCase())
  }
  return s
}

const nf = new Intl.NumberFormat('es-AR')

export function precioLargo(a: Aviso): string {
  if (a.precio_num == null) return 'Consultar'
  return (a.moneda === 'USD' ? 'US$ ' : '$ ') + nf.format(a.precio_num)
}

/** Para los pines del mapa: "$620k", "$1,2M", "US$900". */
export function precioCorto(a: Aviso): string {
  const n = a.precio_num
  if (n == null) return 'Consultar'
  const pre = a.moneda === 'USD' ? 'US$' : '$'
  if (n >= 1_000_000) return `${pre}${(n / 1_000_000).toLocaleString('es-AR', { maximumFractionDigits: 1 })}M`
  if (n >= 10_000) return `${pre}${Math.round(n / 1000)}k`
  return pre + nf.format(n)
}

export const precioCompacto = (n: number) =>
  n >= 1_000_000 ? `$${(n / 1_000_000).toLocaleString('es-AR', { maximumFractionDigits: 2 })}M` : `$${Math.round(n / 1000)}k`

export function dormitoriosTexto(d: number | null): string | null {
  if (d == null) return null
  if (d === 0) return 'Monoambiente'
  return `${d} dorm.`
}

export const tipoTexto = (t: Tipo) => (t === 'casa' ? 'Casa' : 'Departamento')

const rtf = new Intl.RelativeTimeFormat('es', { numeric: 'auto' })

export function hace(iso: string | null | undefined): string {
  if (!iso) return ''
  const seg = (new Date(iso).getTime() - Date.now()) / 1000
  const abs = Math.abs(seg)
  if (abs < 3600) return rtf.format(Math.round(seg / 60), 'minute')
  if (abs < 86400) return rtf.format(Math.round(seg / 3600), 'hour')
  if (abs < 86400 * 30) return rtf.format(Math.round(seg / 86400), 'day')
  return rtf.format(Math.round(seg / (86400 * 30)), 'month')
}

export const horasDesde = (iso: string | null) => (iso ? (Date.now() - new Date(iso).getTime()) / 36e5 : Infinity)
export const esNuevo = (a: Aviso) => horasDesde(a.primera_vez) < 48

export const portales = (a: Aviso) => [...new Set(a.enlaces.map(e => e.portal))]

/** Cuántos avisos del mapa publica cada inmobiliaria o portal (un aviso en varios sitios cuenta para cada uno). */
export function avisosPorPortal(avisos: Aviso[]): [string, number][] {
  const n = new Map<string, number>()
  for (const a of avisos) for (const p of new Set(a.enlaces.map(e => e.portal))) n.set(p, (n.get(p) ?? 0) + 1)
  return [...n].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'es'))
}
