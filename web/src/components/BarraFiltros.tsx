import { type ReactNode, useEffect, useMemo, useState } from 'react'
import { Building2, ChevronDown, House, LayoutGrid, RotateCcw, Search, SlidersHorizontal, X } from 'lucide-react'
import { type Aviso, type Tipo, portales, precioCompacto } from '../datos'
import { type Filtros, FILTROS_VACIOS, SIN_BARRIO, cantidadActivos } from '../filtros'
import { createPortal } from 'react-dom'
import Desplegable from './Desplegable'

const TOPE = 2_000_000     // el extremo derecho del rango significa "sin máximo"
const PASO = 25_000
const BARRAS = 36

interface Props {
  filtros: Filtros
  cambiar: (p: Partial<Filtros>) => void
  todos: Aviso[]
  resultados: number
}

export default function BarraFiltros({ filtros: f, cambiar, todos, resultados }: Props) {
  const pie = (limpiar: Partial<Filtros>) => (cerrar: () => void) => (
    <div className="flex items-center justify-between">
      <button type="button" onClick={() => cambiar(limpiar)} className="text-sm font-medium text-zinc-600 underline-offset-4 hover:underline">
        Borrar
      </button>
      <button type="button" onClick={cerrar} className="rounded-xl bg-zinc-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-zinc-800">
        Ver {resultados.toLocaleString('es-AR')} avisos
      </button>
    </div>
  )

  const conteoBarrios = useMemo(() => contar(todos, a => [a.barrio ?? SIN_BARRIO]), [todos])
  const conteoInmo = useMemo(() => contar(todos, portales), [todos])
  const activos = cantidadActivos(f)
  const movil = useMovil()
  const [hoja, setHoja] = useState(false)
  const mas = [f.usd, !f.aprox, !f.sinDato].filter(Boolean).length

  // Cada filtro es una "sección": en escritorio una píldora con panel, en móvil un ítem de la hoja de filtros
  const secciones: Seccion[] = [
    { id: 'precio', nombre: 'Precio', etiqueta: etiquetaPrecio(f), activo: !!(f.pmin || f.pmax), titulo: 'Precio mensual',
      ancho: 380, limpiar: { pmin: null, pmax: null }, contenido: <Precio f={f} cambiar={cambiar} todos={todos} /> },
    { id: 'dorm', nombre: 'Dormitorios', etiqueta: etiquetaDorm(f.dorm), activo: f.dorm.length > 0, titulo: 'Dormitorios',
      ancho: 340, limpiar: { dorm: [] }, contenido: (
        <>
          <div className="grid grid-cols-5 gap-2">
            {[[0, 'Mono'], [1, '1'], [2, '2'], [3, '3'], [4, '4+']].map(([v, t]) => {
              const on = f.dorm.includes(v as number)
              return (
                <button key={v} type="button" aria-pressed={on}
                        onClick={() => cambiar({ dorm: on ? f.dorm.filter(x => x !== v) : [...f.dorm, v as number] })}
                        className={`h-11 rounded-xl border text-sm font-medium transition ${on
                          ? 'border-zinc-900 bg-zinc-900 text-white' : 'border-zinc-200 hover:border-zinc-400'}`}>
                  {t}
                </button>
              )
            })}
          </div>
          <p className="mt-3 text-xs text-zinc-500">Podés elegir varios. "Mono" es monoambiente.</p>
        </>
      ) },
    { id: 'barrio', nombre: 'Barrio', etiqueta: etiquetaLista(f.barrios, 'Barrio', 'barrios'), activo: f.barrios.length > 0,
      titulo: 'Barrios', limpiar: { barrios: [] }, contenido: (
        <ListaOpciones conteo={conteoBarrios} elegidos={f.barrios} placeholder="Buscar barrio"
                       onChange={barrios => cambiar({ barrios })} />
      ) },
    { id: 'inmo', nombre: 'Inmobiliaria', etiqueta: etiquetaLista(f.inmobiliarias, 'Inmobiliaria', 'inmobiliarias'),
      activo: f.inmobiliarias.length > 0, titulo: 'Inmobiliarias y portales', limpiar: { inmobiliarias: [] }, contenido: (
        <ListaOpciones conteo={conteoInmo} elegidos={f.inmobiliarias} placeholder="Buscar inmobiliaria"
                       onChange={inmobiliarias => cambiar({ inmobiliarias })} />
      ) },
    { id: 'dias', nombre: 'Publicación', etiqueta: DIAS.find(([d]) => d === f.dias)?.[2] ?? 'Publicación', activo: !!f.dias,
      titulo: 'Detectado en el mapa', ancho: 300, limpiar: { dias: null }, contenido: (
        <div className="space-y-1">
          {DIAS.map(([d, texto]) => (
            <label key={texto} className="flex cursor-pointer items-center gap-3 rounded-xl px-2 py-2.5 hover:bg-zinc-50">
              <input type="radio" name="dias" checked={f.dias === d} onChange={() => cambiar({ dias: d })}
                     className="size-4 accent-teal-700" />
              <span className="text-sm">{texto}</span>
            </label>
          ))}
        </div>
      ) },
    { id: 'mas', nombre: 'Más filtros', etiqueta: mas ? `Más filtros · ${mas}` : 'Más filtros', activo: mas > 0,
      titulo: 'Más filtros', ancho: 360, limpiar: { usd: false, aprox: true, sinDato: true }, contenido: (
        <div className="divide-y divide-zinc-100">
          <Interruptor valor={f.usd} onChange={usd => cambiar({ usd })} titulo="Incluir avisos en dólares"
                       detalle="No se comparan con el rango de precio en pesos." />
          <Interruptor valor={f.aprox} onChange={aprox => cambiar({ aprox })} titulo="Ubicación aproximada"
                       detalle="Avisos sin dirección exacta, ubicados en el centro de su barrio." />
          <Interruptor valor={f.sinDato} onChange={sinDato => cambiar({ sinDato })} titulo="Avisos con datos incompletos"
                       detalle="Sin precio publicado o sin cantidad de dormitorios." />
        </div>
      ) },
  ]

  const tipo = (
    <Segmentado
      valor={f.tipo}
      opciones={[
        [null as Tipo | null, 'Todo', <LayoutGrid key="t" className="size-3.5" />],
        ['departamento' as Tipo, 'Deptos', <Building2 key="d" className="size-3.5" />],
        ['casa' as Tipo, 'Casas', <House key="c" className="size-3.5" />],
      ]}
      onChange={tipo => cambiar({ tipo })}
    />
  )

  if (movil) {
    const nActivos = secciones.filter(s => s.activo).length
    return (
      <div className="flex items-center justify-between gap-2 px-4 py-2.5">
        {tipo}
        <button type="button" onClick={() => setHoja(true)} aria-haspopup="dialog"
                className={`flex h-9 shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-sm font-medium transition ${nActivos
                  ? 'border-zinc-900 bg-zinc-900 text-white' : 'border-zinc-200 bg-white text-zinc-700'}`}>
          <SlidersHorizontal className="size-3.5" /> Filtros
          {nActivos > 0 && <span className="grid size-5 place-items-center rounded-full bg-white text-xs font-semibold text-zinc-900">{nActivos}</span>}
        </button>
        {hoja && <HojaFiltros secciones={secciones} resultados={resultados} onCerrar={() => setHoja(false)}
                              onLimpiar={() => cambiar({ ...FILTROS_VACIOS, tipo: f.tipo })} />}
      </div>
    )
  }

  return (
    <div className="flex items-center gap-2 overflow-x-auto px-4 py-2.5 [scrollbar-width:none] lg:px-5">
      {tipo}
      {secciones.map(s => (
        <Desplegable key={s.id} etiqueta={s.etiqueta} activo={s.activo} titulo={s.titulo} ancho={s.ancho}
                     pie={pie(s.limpiar)}>
          {s.contenido}
        </Desplegable>
      ))}

      {activos > 0 && (
        <button type="button" onClick={() => cambiar(FILTROS_VACIOS)}
                className="flex h-9 shrink-0 items-center gap-1.5 rounded-full px-3 text-sm font-medium text-zinc-600 hover:bg-zinc-100">
          <RotateCcw className="size-3.5" /> Limpiar
        </button>
      )}
    </div>
  )
}

interface Seccion {
  id: string
  nombre: string      // título del ítem en la hoja de móvil
  etiqueta: string    // texto de la píldora (con el valor elegido)
  activo: boolean
  titulo: string
  ancho?: number
  limpiar: Partial<Filtros>
  contenido: ReactNode
}

/** Hoja inferior de móvil: todos los filtros como secciones que se despliegan de a una. */
function HojaFiltros({ secciones, resultados, onCerrar, onLimpiar }:
  { secciones: Seccion[]; resultados: number; onCerrar: () => void; onLimpiar: () => void }) {
  const [abierta, setAbierta] = useState<string | null>(null)
  const hayActivos = secciones.some(s => s.activo)

  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') onCerrar() }
    document.addEventListener('keydown', esc)
    const antes = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => { document.removeEventListener('keydown', esc); document.body.style.overflow = antes }
  }, [onCerrar])

  return createPortal(
    <>
      <div className="fixed inset-0 z-40 bg-zinc-950/40 animate-[aparecer_.15s]" onClick={onCerrar} />
      <div role="dialog" aria-modal="true" aria-label="Filtros"
           className="fixed inset-x-0 bottom-0 z-50 flex max-h-[88dvh] flex-col rounded-t-3xl bg-white shadow-2xl animate-[subir_.2s_ease-out]">
        <div className="flex items-center justify-between px-5 pt-4 pb-2">
          <h3 className="text-[15px] font-semibold">Filtros</h3>
          <button type="button" onClick={onCerrar} className="-mr-2 rounded-full p-1.5 text-zinc-500 hover:bg-zinc-100" aria-label="Cerrar">
            <X className="size-4" />
          </button>
        </div>
        <div className="overflow-y-auto px-5 [--tope-sticky:0px]">
          {secciones.map(s => {
            const abierta_ = abierta === s.id
            return (
              <div key={s.id} className="border-b border-zinc-100 last:border-0">
                <button type="button" aria-expanded={abierta_} onClick={() => setAbierta(abierta_ ? null : s.id)}
                        className="flex w-full items-center gap-3 py-3.5 text-left">
                  <span className="text-sm font-medium">{s.nombre}</span>
                  <span className={`ml-auto truncate text-sm ${s.activo ? 'font-medium text-teal-700' : 'text-zinc-400'}`}>
                    {s.activo ? s.etiqueta : 'Todos'}
                  </span>
                  <ChevronDown className={`size-4 shrink-0 text-zinc-400 transition ${abierta_ ? 'rotate-180' : ''}`} />
                </button>
                {abierta_ && <div className="pb-4">{s.contenido}</div>}
              </div>
            )
          })}
        </div>
        <div className="flex items-center justify-between border-t border-zinc-100 px-5 py-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
          <button type="button" onClick={onLimpiar} disabled={!hayActivos}
                  className="text-sm font-medium text-zinc-600 underline-offset-4 hover:underline disabled:opacity-40">
            Borrar todo
          </button>
          <button type="button" onClick={onCerrar} className="rounded-xl bg-zinc-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-zinc-800">
            Ver {resultados.toLocaleString('es-AR')} avisos
          </button>
        </div>
      </div>
    </>,
    document.body,
  )
}

// ---------------------------------------------------------------- piezas

/** Mismo corte que Desplegable: hasta 640 px es móvil. */
function useMovil() {
  const [movil, setMovil] = useState(() => matchMedia('(max-width: 640px)').matches)
  useEffect(() => {
    const q = matchMedia('(max-width: 640px)')
    const cambio = () => setMovil(q.matches)
    q.addEventListener('change', cambio)
    return () => q.removeEventListener('change', cambio)
  }, [])
  return movil
}

const DIAS: [number | null, string, string][] = [
  [null, 'Cuando sea', 'Publicación'],
  [1, 'Últimas 24 horas', 'Últimas 24 h'],
  [3, 'Últimos 3 días', 'Últimos 3 días'],
  [7, 'Última semana', 'Última semana'],
  [30, 'Último mes', 'Último mes'],
]

function Segmentado<T>({ valor, opciones, onChange }:
  { valor: T; opciones: [T, string, ReactNode][]; onChange: (v: T) => void }) {
  return (
    <div className="flex h-9 shrink-0 items-center rounded-full bg-zinc-100 p-1" role="radiogroup" aria-label="Tipo de propiedad">
      {opciones.map(([v, texto, icono]) => (
        <button key={texto} type="button" role="radio" aria-checked={v === valor} onClick={() => onChange(v)}
                className={`flex h-7 items-center gap-1.5 rounded-full px-3 max-sm:px-2.5 text-sm font-medium transition ${v === valor
                  ? 'bg-white text-zinc-900 shadow-sm' : 'text-zinc-500 hover:text-zinc-800'}`}>
          <span className="max-sm:hidden">{icono}</span>{texto}
        </button>
      ))}
    </div>
  )
}

function Precio({ f, cambiar, todos }: { f: Filtros; cambiar: (p: Partial<Filtros>) => void; todos: Aviso[] }) {
  const min = f.pmin ?? 0
  const max = f.pmax ?? TOPE
  const barras = useMemo(() => {
    const b = new Array(BARRAS).fill(0)
    for (const a of todos) {
      if (a.moneda === 'USD' || a.precio_num == null) continue
      b[Math.min(BARRAS - 1, Math.floor(a.precio_num / (TOPE / BARRAS)))]++
    }
    const tope = Math.max(...b, 1)
    return b.map(n => n / tope)
  }, [todos])

  const fijar = (lo: number, hi: number) => cambiar({ pmin: lo > 0 ? lo : null, pmax: hi < TOPE ? hi : null })

  return (
    <div>
      <div className="flex h-16 items-end gap-[2px]" aria-hidden>
        {barras.map((h, i) => {
          const desde = (i * TOPE) / BARRAS
          const dentro = desde + TOPE / BARRAS > min && desde < max
          return <div key={i} className={`flex-1 rounded-t-sm transition-colors ${dentro ? 'bg-teal-600' : 'bg-zinc-200'}`}
                      style={{ height: `${Math.max(4, h * 100)}%` }} />
        })}
      </div>
      <div className="rango relative h-6">
        <input type="range" min={0} max={TOPE} step={PASO} value={min} aria-label="Precio mínimo"
               onChange={e => fijar(Math.min(Number(e.target.value), max - PASO), max)} />
        <input type="range" min={0} max={TOPE} step={PASO} value={max} aria-label="Precio máximo"
               onChange={e => fijar(min, Math.max(Number(e.target.value), min + PASO))} />
      </div>
      <div className="mt-3 grid grid-cols-2 gap-3">
        <CampoPrecio etiqueta="Mínimo" valor={f.pmin} onChange={pmin => cambiar({ pmin })} />
        <CampoPrecio etiqueta="Máximo" valor={f.pmax} onChange={pmax => cambiar({ pmax })} placeholder="Sin tope" />
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        {[400_000, 600_000, 800_000, 1_000_000].map(v => (
          <button key={v} type="button" onClick={() => cambiar({ pmin: null, pmax: v })}
                  className={`rounded-full border px-3 py-1.5 text-xs font-medium transition ${f.pmax === v && !f.pmin
                    ? 'border-teal-700 bg-teal-50 text-teal-800' : 'border-zinc-200 text-zinc-600 hover:border-zinc-400'}`}>
            Hasta {precioCompacto(v)}
          </button>
        ))}
      </div>
    </div>
  )
}

function CampoPrecio({ etiqueta, valor, onChange, placeholder = '0' }:
  { etiqueta: string; valor: number | null; onChange: (v: number | null) => void; placeholder?: string }) {
  return (
    <label className="block rounded-xl border border-zinc-200 px-3 py-1.5 focus-within:border-zinc-900">
      <span className="block text-[11px] font-medium text-zinc-500">{etiqueta}</span>
      <span className="flex items-center gap-1 text-sm">
        $<input inputMode="numeric" placeholder={placeholder} className="w-full bg-transparent outline-none"
                value={valor ? valor.toLocaleString('es-AR') : ''}
                onChange={e => { const n = Number(e.target.value.replace(/\D/g, '')); onChange(n > 0 ? n : null) }} />
      </span>
    </label>
  )
}

function ListaOpciones({ conteo, elegidos, onChange, placeholder }:
  { conteo: [string, number][]; elegidos: string[]; onChange: (v: string[]) => void; placeholder: string }) {
  const [q, setQ] = useState('')
  const norm = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
  const visibles = conteo.filter(([n]) => norm(n).includes(norm(q)))
  return (
    <div>
      <div className="sticky top-[var(--tope-sticky,3rem)] z-10 -mx-1 bg-white px-1 pb-2">
        <div className="flex items-center gap-2 rounded-xl border border-zinc-200 px-3 focus-within:border-zinc-900">
          <Search className="size-4 text-zinc-400" />
          <input type="search" value={q} onChange={e => setQ(e.target.value)} placeholder={placeholder}
                 className="h-10 w-full bg-transparent text-sm outline-none" />
        </div>
      </div>
      <div className="space-y-0.5">
        {visibles.map(([nombre, n]) => {
          const on = elegidos.includes(nombre)
          return (
            <label key={nombre} className="flex cursor-pointer items-center gap-3 rounded-lg px-2 py-2 hover:bg-zinc-50">
              <input type="checkbox" checked={on} className="size-4 rounded accent-teal-700"
                     onChange={() => onChange(on ? elegidos.filter(x => x !== nombre) : [...elegidos, nombre])} />
              <span className="flex-1 text-sm">{nombre}</span>
              <span className="text-xs tabular-nums text-zinc-400">{n}</span>
            </label>
          )
        })}
        {!visibles.length && <p className="px-2 py-4 text-sm text-zinc-500">Sin coincidencias.</p>}
      </div>
    </div>
  )
}

function Interruptor({ valor, onChange, titulo, detalle }:
  { valor: boolean; onChange: (v: boolean) => void; titulo: string; detalle: string }) {
  return (
    <label className="flex cursor-pointer items-start gap-4 py-3">
      <span className="flex-1">
        <span className="block text-sm font-medium">{titulo}</span>
        <span className="block text-xs text-zinc-500">{detalle}</span>
      </span>
      <input type="checkbox" role="switch" checked={valor} onChange={e => onChange(e.target.checked)} className="interruptor" />
    </label>
  )
}

// ---------------------------------------------------------------- etiquetas

function etiquetaPrecio(f: Filtros) {
  const usd = f.usd ? ' + US$' : ''
  if (f.pmin && f.pmax) return `${precioCompacto(f.pmin)} – ${precioCompacto(f.pmax)}${usd}`
  if (f.pmax) return `Hasta ${precioCompacto(f.pmax)}${usd}`
  if (f.pmin) return `Desde ${precioCompacto(f.pmin)}${usd}`
  return 'Precio'
}

function etiquetaDorm(d: number[]) {
  if (!d.length) return 'Dormitorios'
  const t = [...d].sort().map(n => (n === 0 ? 'Mono' : n === 4 ? '4+' : String(n)))
  return d.length === 1 && d[0] === 0 ? 'Monoambiente' : `${t.join(', ')} dorm.`
}

function etiquetaLista(v: string[], singular: string, plural: string) {
  if (!v.length) return singular
  if (v.length === 1) return v[0].length > 22 ? v[0].slice(0, 20) + '…' : v[0]
  return `${v.length} ${plural}`
}

function contar(avisos: Aviso[], clave: (a: Aviso) => string[]): [string, number][] {
  const c = new Map<string, number>()
  for (const a of avisos) for (const k of clave(a)) c.set(k, (c.get(k) ?? 0) + 1)
  return [...c].sort((a, b) => a[0].localeCompare(b[0], 'es'))
}
