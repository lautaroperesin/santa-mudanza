import { type ReactNode, useState } from 'react'
import { ArrowUpRight, BedDouble, Building2, Check, House, Link2, MapPin, X } from 'lucide-react'
import { type Aviso, dormitoriosTexto, hace, precioCorto, precioLargo, tipoTexto } from '../datos'

/** Ficha flotante del aviso elegido en el mapa (abajo a la izquierda; hoja inferior en el celular). */
export function Detalle({ aviso: a, nuevo, onCerrar }: { aviso: Aviso; nuevo: boolean; onCerrar: () => void }) {
  const [copiado, setCopiado] = useState(false)
  const IconoTipo = a.tipo === 'casa' ? House : Building2
  const compartir = async () => {
    const url = location.href
    if (navigator.share && matchMedia('(pointer: coarse)').matches) {
      await navigator.share({ title: a.titulo, url }).catch(() => {})
      return
    }
    await navigator.clipboard.writeText(url)
    setCopiado(true)
    setTimeout(() => setCopiado(false), 1800)
  }

  return (
    <Flotante onCerrar={onCerrar} etiqueta="Detalle del aviso">
      <div className="pr-8">
        <div className="flex flex-wrap items-center gap-2">
          {nuevo && <span className="rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-700 ring-1 ring-teal-600/20">Nuevo</span>}
          <span className="text-xs text-zinc-500">Detectado {hace(a.primera_vez)}</span>
        </div>
        <p className="mt-1.5 text-2xl font-semibold tracking-tight tabular-nums">
          {precioLargo(a)}
          {a.moneda === 'ARS' && a.precio_num != null && <span className="ml-1 text-sm font-normal text-zinc-500">/ mes</span>}
        </p>
        <h2 className="mt-1 text-[15px] leading-snug text-zinc-700">{a.titulo}</h2>
      </div>

      <dl className="mt-4 grid grid-cols-2 gap-2 text-sm">
        <Dato icono={<IconoTipo className="size-4" />} texto={tipoTexto(a.tipo)} />
        <Dato icono={<BedDouble className="size-4" />} texto={dormitoriosTexto(a.dormitorios) ?? 'Sin dato'} />
        <Dato icono={<MapPin className="size-4" />} texto={a.barrio ?? 'Barrio sin dato'} ancho />
        {a.direccion && a.direccion !== a.titulo && <p className="col-span-2 truncate px-1 text-xs text-zinc-500">{a.direccion}</p>}
      </dl>
      {a.precision === 'barrio' && (
        <p className="mt-3 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800">
          El aviso no publica la dirección: el pin está en el centro del barrio.
        </p>
      )}

      <div className="mt-4 space-y-2">
        {a.enlaces.map(e => (
          <a key={e.link} href={e.link} target="_blank" rel="noopener noreferrer"
             className="flex items-center justify-between rounded-xl bg-zinc-900 px-4 py-3 text-sm font-semibold text-white transition hover:bg-zinc-800">
            Ver en {e.portal} <ArrowUpRight className="size-4" />
          </a>
        ))}
        <button type="button" onClick={compartir}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-zinc-200 px-4 py-2.5 text-sm font-medium text-zinc-700 hover:bg-zinc-50">
          {copiado ? <><Check className="size-4 text-teal-600" /> Enlace copiado</> : <><Link2 className="size-4" /> Compartir</>}
        </button>
      </div>
    </Flotante>
  )
}

/** Lista de avisos que caen en el mismo punto (mismo edificio): no se separan con zoom. */
export function Grupo({ avisos, onElegir, onCerrar }: { avisos: Aviso[]; onElegir: (id: string) => void; onCerrar: () => void }) {
  return (
    <Flotante onCerrar={onCerrar} etiqueta="Avisos en este punto">
      <h2 className="pr-8 text-[15px] font-semibold">{avisos.length} avisos en este punto</h2>
      <p className="text-xs text-zinc-500">Misma dirección o edificio.</p>
      <ul className="mt-3 max-h-72 space-y-1 overflow-y-auto">
        {avisos.map(a => (
          <li key={a.id}>
            <button type="button" onClick={() => onElegir(a.id)}
                    className="flex w-full items-center gap-3 rounded-xl px-2 py-2 text-left hover:bg-zinc-50">
              <span className="w-20 shrink-0 font-semibold tabular-nums">{precioCorto(a)}</span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm">{a.titulo}</span>
                <span className="block truncate text-xs text-zinc-500">
                  {[dormitoriosTexto(a.dormitorios), a.enlaces[0]?.portal].filter(Boolean).join(' · ')}
                </span>
              </span>
            </button>
          </li>
        ))}
      </ul>
    </Flotante>
  )
}

function Flotante({ children, onCerrar, etiqueta }: { children: ReactNode; onCerrar: () => void; etiqueta: string }) {
  return (
    <section aria-label={etiqueta}
             className="pointer-events-auto absolute inset-x-0 bottom-0 z-20 max-h-[75%] overflow-y-auto rounded-t-3xl bg-white p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] shadow-[0_-8px_30px_rgba(0,0,0,.15)] animate-[subir_.2s_ease-out]
                        sm:inset-x-auto sm:bottom-4 sm:left-4 sm:w-[370px] sm:rounded-3xl sm:shadow-2xl sm:shadow-zinc-900/20">
      <button type="button" onClick={onCerrar} aria-label="Cerrar"
              className="absolute top-4 right-4 rounded-full bg-zinc-100 p-1.5 text-zinc-600 hover:bg-zinc-200">
        <X className="size-4" />
      </button>
      {children}
    </section>
  )
}

function Dato({ icono, texto, ancho }: { icono: ReactNode; texto: string; ancho?: boolean }) {
  return (
    <div className={`flex min-w-0 items-center gap-2 rounded-xl bg-zinc-50 px-3 py-2 text-zinc-700 ${ancho ? 'col-span-2' : ''}`}>
      <span className="text-zinc-400">{icono}</span><span className="truncate">{texto}</span>
    </div>
  )
}
