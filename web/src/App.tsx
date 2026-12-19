import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Info, List, Map as IconoMapa } from 'lucide-react'
import { type Aviso, avisosPorPortal, cargarAvisos, hace, horasDesde, limpiarTitulo, precioLargo } from './datos'
import { type Filtros, type Orden, aURL, cumple, desdeURL, FILTROS_VACIOS, ordenar } from './filtros'
import BarraFiltros from './components/BarraFiltros'
import Mapa, { type Enfoque, type Limites } from './components/Mapa'
import Tarjeta, { TarjetaEsqueleto } from './components/Tarjeta'
import { Detalle, Grupo } from './components/Detalle'
import Acerca from './components/Acerca'

const POR_PAGINA = 40
const TITULO = document.title
const inicial = desdeURL(location.search)

export default function App() {
  const [todos, setTodos] = useState<Aviso[] | null>(null)
  const [actualizado, setActualizado] = useState<string | null>(null)
  const [error, setError] = useState(false)

  const [filtros, setFiltros] = useState<Filtros>(inicial.filtros)
  const [orden, setOrden] = useState<Orden>(inicial.orden)
  const [seleccionado, setSeleccionado] = useState<string | null>(inicial.aviso)
  const [grupo, setGrupo] = useState<string[] | null>(null)
  const [resaltado, setResaltado] = useState<string | null>(null)
  const [limites, setLimites] = useState<Limites | null>(null)
  const [soloZona, setSoloZona] = useState(true)
  const [vista, setVista] = useState<'mapa' | 'lista'>('mapa')
  const [acerca, setAcerca] = useState(false)
  const [enfoque, setEnfoque] = useState<Enfoque | null>(null)
  const [mostrar, setMostrar] = useState(POR_PAGINA)
  const lista = useRef<HTMLDivElement>(null)

  useEffect(() => {
    cargarAvisos()
      .then(d => {
        setTodos(d.avisos)
        setActualizado(d.actualizado)
        if (inicial.aviso && d.avisos.some(a => a.id === inicial.aviso)) {
          setEnfoque({ tipo: 'aviso', id: inicial.aviso, n: Date.now() })
        } else setSeleccionado(null)
      })
      .catch(() => setError(true))
  }, [])

  // la URL refleja la búsqueda, para poder compartirla
  useEffect(() => {
    history.replaceState(null, '', aURL(filtros, orden, seleccionado))
  }, [filtros, orden, seleccionado])

  const filtrados = useMemo(() => (todos ?? []).filter(a => cumple(a, filtros)), [todos, filtros])
  const enZona = useMemo(() => {
    if (!soloZona || !limites) return filtrados
    const [o, s, e, n] = limites
    return filtrados.filter(a => a.lng >= o && a.lng <= e && a.lat >= s && a.lat <= n)
  }, [filtrados, limites, soloZona])
  const ordenados = useMemo(() => ordenar(enZona, orden), [enZona, orden])

  // "Nuevo": detectado en las últimas 48 h, sin contar la carga inicial de la base (todo tiene esa fecha)
  const nuevos = useMemo(() => {
    const fechas = (todos ?? []).map(a => a.primera_vez).filter(Boolean).sort() as string[]
    const inicio = fechas.length ? new Date(fechas[0]).getTime() + 3 * 36e5 : 0
    return new Set((todos ?? []).filter(a => horasDesde(a.primera_vez) < 48 && new Date(a.primera_vez!).getTime() > inicio).map(a => a.id))
  }, [todos])

  const porId = useMemo(() => new Map((todos ?? []).map(a => [a.id, a])), [todos])
  const elegido = seleccionado ? porId.get(seleccionado) : undefined
  // fuentes = inmobiliarias con al menos un aviso en el mapa (mismo criterio que la lista de Acerca)
  const fuentes = useMemo(() => todos ? avisosPorPortal(todos).length : null, [todos])

  // el título de la pestaña acompaña al aviso abierto (historial, favoritos, pestañas)
  useEffect(() => {
    document.title = elegido
      ? `${limpiarTitulo(elegido.titulo)} · ${precioLargo(elegido)} · Santa Mudanza`
      : TITULO
  }, [elegido])

  const cambiar = useCallback((p: Partial<Filtros>) => {
    setFiltros(f => ({ ...f, ...p }))
    setMostrar(POR_PAGINA)
    setGrupo(null)
  }, [])

  const elegirEnMapa = useCallback((id: string | null) => {
    setSeleccionado(id)
    if (id) setGrupo(null)
  }, [])

  const elegirDesdeLista = (id: string) => {
    setSeleccionado(id)
    setGrupo(null)
    setEnfoque({ tipo: 'aviso', id, n: Date.now() })
    setVista('mapa')
  }

  // al elegir un pin, la tarjeta correspondiente se lleva a la vista
  useEffect(() => {
    if (!seleccionado || !lista.current) return
    lista.current.querySelector(`[data-id="${CSS.escape(seleccionado)}"]`)?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }, [seleccionado])

  const onMover = useCallback((l: Limites) => { setLimites(l); setMostrar(POR_PAGINA) }, [])
  const cerrarAcerca = useCallback(() => setAcerca(false), [])

  return (
    <div className="flex h-dvh flex-col bg-white">
      {/* ------------------------------------------------------------ encabezado */}
      <header className="flex h-16 shrink-0 items-center gap-3 border-b border-zinc-200 px-4 lg:px-5">
        <a href="/" className="flex items-center gap-3" aria-label="Inicio">
          <img src="/favicon.svg" alt="" className="size-9 rounded-xl shadow-sm shadow-teal-900/20" />
          <div className="leading-tight">
            <h1 className="text-[17px] font-semibold tracking-tight">Santa <span className="text-teal-700">Mudanza</span></h1>
            <p className="hidden text-xs text-zinc-500 sm:block">
              {todos ? <>Alquileres en Santa Fe · {todos.length.toLocaleString('es-AR')} avisos en el mapa{fuentes ? ` de ${fuentes} inmobiliarias y portales` : ''} · <span className={horasDesde(actualizado) > 3 ? 'font-medium text-amber-700' : undefined}
                       title={horasDesde(actualizado) > 3 ? 'Los datos no se actualizan hace más de 3 horas' : undefined}>actualizado {hace(actualizado)}</span></>
                     : 'Cargando avisos…'}
            </p>
          </div>
        </a>
        <button type="button" onClick={() => setAcerca(true)}
                className="ml-auto flex items-center gap-1.5 rounded-full px-3 py-2 text-sm font-medium text-zinc-600 hover:bg-zinc-100">
          <Info className="size-4" /> <span className="hidden sm:inline">Acerca de</span>
        </button>
      </header>

      <div className="shrink-0 border-b border-zinc-200">
        <BarraFiltros filtros={filtros} cambiar={cambiar} todos={todos ?? []} resultados={filtrados.length} />
      </div>

      <main className="relative flex min-h-0 flex-1">
        {/* ------------------------------------------------------------ lista */}
        <section aria-label="Resultados"
                 className={`${vista === 'lista' ? 'flex' : 'hidden'} min-h-0 w-full flex-col border-r border-zinc-200 bg-zinc-50/60 lg:flex lg:w-[min(560px,42vw)]`}>
          <div className="flex items-center justify-between gap-3 px-4 pt-4 pb-3 lg:px-5">
            <div>
              <p className="text-[15px] font-semibold" aria-live="polite">
                {todos ? `${ordenados.length.toLocaleString('es-AR')} ${ordenados.length === 1 ? 'aviso' : 'avisos'}` : 'Buscando…'}
              </p>
              <label className="mt-0.5 flex cursor-pointer items-center gap-2 text-xs text-zinc-500">
                <input type="checkbox" checked={soloZona} onChange={e => setSoloZona(e.target.checked)} className="size-3.5 accent-teal-700" />
                Solo en la zona del mapa {soloZona && filtrados.length !== ordenados.length && `(de ${filtrados.length})`}
              </label>
            </div>
            <select value={orden} onChange={e => setOrden(e.target.value as Orden)} aria-label="Ordenar"
                    className="h-9 rounded-full border border-zinc-200 bg-white px-3 text-sm font-medium text-zinc-700 outline-none hover:border-zinc-300">
              <option value="recientes">Más recientes</option>
              <option value="precio">Menor precio</option>
              <option value="-precio">Mayor precio</option>
            </select>
          </div>

          <div ref={lista} className="min-h-0 flex-1 space-y-3 overflow-y-auto px-4 pb-28 lg:px-5 lg:pb-6">
            {error && <Vacio titulo="No se pudieron cargar los avisos" texto="Probá recargar la página en un rato." />}
            {!todos && !error && Array.from({ length: 6 }, (_, i) => <TarjetaEsqueleto key={i} />)}
            {todos && !filtrados.length && (
              <Vacio titulo="Ningún aviso cumple estos filtros" texto="Probá ampliar el precio o quitar algún filtro."
                     accion="Limpiar filtros" onAccion={() => cambiar(FILTROS_VACIOS)} />
            )}
            {todos && filtrados.length > 0 && !ordenados.length && (
              <Vacio titulo="No hay avisos en esta zona del mapa" texto={`Hay ${filtrados.length} en otras zonas.`}
                     accion="Ver todos en el mapa" onAccion={() => setEnfoque({ tipo: 'todos', n: Date.now() })} />
            )}
            {ordenados.slice(0, mostrar).map(a => (
              <Tarjeta key={a.id} aviso={a} nuevo={nuevos.has(a.id)} seleccionado={a.id === seleccionado}
                       onElegir={() => elegirDesdeLista(a.id)}
                       onResaltar={on => setResaltado(on ? a.id : null)} />
            ))}
            {ordenados.length > mostrar && (
              <button type="button" onClick={() => setMostrar(m => m + POR_PAGINA)}
                      className="w-full rounded-2xl border border-zinc-200 bg-white py-3 text-sm font-medium text-zinc-700 hover:bg-zinc-50">
                Mostrar más ({ordenados.length - mostrar} restantes)
              </button>
            )}
          </div>
        </section>

        {/* ------------------------------------------------------------ mapa */}
        <section className={`${vista === 'mapa' ? 'block' : 'hidden'} relative min-w-0 flex-1 lg:block`}>
          <Mapa avisos={filtrados} nuevos={nuevos} seleccionado={seleccionado} resaltado={resaltado} enfoque={enfoque}
                onSeleccionar={elegirEnMapa} onGrupo={ids => { setGrupo(ids); setSeleccionado(null) }} onMover={onMover} />
          {elegido && <Detalle aviso={elegido} nuevo={nuevos.has(elegido.id)} onCerrar={() => setSeleccionado(null)} />}
          {grupo && !elegido && (
            <Grupo avisos={grupo.map(id => porId.get(id)).filter(Boolean) as Aviso[]}
                   onElegir={id => setSeleccionado(id)} onCerrar={() => setGrupo(null)} />
          )}
        </section>

        {/* ------------------------------------------------------------ alternar mapa/lista (celular) */}
        {!(vista === 'mapa' && (elegido || grupo)) && (
          <button type="button" onClick={() => setVista(v => (v === 'mapa' ? 'lista' : 'mapa'))}
                  className="absolute bottom-[max(1.25rem,env(safe-area-inset-bottom))] left-1/2 z-30 flex -translate-x-1/2 items-center gap-2 rounded-full bg-zinc-900 px-5 py-3 text-sm font-semibold text-white shadow-xl shadow-zinc-900/25 transition active:scale-95 lg:hidden">
            {vista === 'mapa'
              ? <><List className="size-4" /> Lista · {ordenados.length.toLocaleString('es-AR')}</>
              : <><IconoMapa className="size-4" /> Mapa</>}
          </button>
        )}
      </main>

      {acerca && <Acerca avisos={todos ?? []} onCerrar={cerrarAcerca} />}
    </div>
  )
}

function Vacio({ titulo, texto, accion, onAccion }: { titulo: string; texto: string; accion?: string; onAccion?: () => void }) {
  return (
    <div className="rounded-2xl border border-dashed border-zinc-300 bg-white px-6 py-10 text-center">
      <p className="font-semibold">{titulo}</p>
      <p className="mt-1 text-sm text-zinc-500">{texto}</p>
      {accion && (
        <button type="button" onClick={onAccion}
                className="mt-4 rounded-full bg-zinc-900 px-4 py-2 text-sm font-semibold text-white hover:bg-zinc-800">
          {accion}
        </button>
      )}
    </div>
  )
}
