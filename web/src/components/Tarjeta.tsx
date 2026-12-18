import { BedDouble, Building2, House, MapPin } from 'lucide-react'
import { type Aviso, dormitoriosTexto, hace, portales, precioLargo, tipoTexto } from '../datos'

interface Props {
  aviso: Aviso
  nuevo: boolean
  seleccionado: boolean
  onElegir: () => void
  onResaltar: (on: boolean) => void
}

export default function Tarjeta({ aviso: a, nuevo, seleccionado, onElegir, onResaltar }: Props) {
  const IconoTipo = a.tipo === 'casa' ? House : Building2
  const ps = portales(a)
  return (
    <article
      tabIndex={0}
      onClick={onElegir}
      onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onElegir() } }}
      onMouseEnter={() => onResaltar(true)}
      onMouseLeave={() => onResaltar(false)}
      onFocus={() => onResaltar(true)}
      onBlur={() => onResaltar(false)}
      data-id={a.id}
      className={`group relative cursor-pointer rounded-2xl border bg-white p-4 transition outline-none
        hover:border-zinc-300 hover:shadow-lg hover:shadow-zinc-900/5 focus-visible:ring-2 focus-visible:ring-teal-600
        ${seleccionado ? 'border-teal-600 ring-1 ring-teal-600' : 'border-zinc-200'}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-lg leading-tight font-semibold tracking-tight tabular-nums">
            {precioLargo(a)}
            {a.moneda === 'ARS' && a.precio_num != null && <span className="ml-1 text-xs font-normal text-zinc-500">/ mes</span>}
          </p>
          <h3 className="mt-1 truncate text-[15px] text-zinc-700">{a.titulo || 'Aviso sin título'}</h3>
        </div>
        <div className="flex shrink-0 flex-col items-end gap-1">
          {nuevo && <span className="rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-700 ring-1 ring-teal-600/20">Nuevo</span>}
          {a.precision === 'barrio' && <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-700 ring-1 ring-amber-600/20">Ubicación aprox.</span>}
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-zinc-600">
        <span className="flex items-center gap-1.5"><IconoTipo className="size-4 text-zinc-400" />{tipoTexto(a.tipo)}</span>
        {a.dormitorios != null && (
          <span className="flex items-center gap-1.5"><BedDouble className="size-4 text-zinc-400" />{dormitoriosTexto(a.dormitorios)}</span>
        )}
        {a.barrio && <span className="flex min-w-0 items-center gap-1.5"><MapPin className="size-4 shrink-0 text-zinc-400" /><span className="truncate">{a.barrio}</span></span>}
      </div>

      <div className="mt-3 flex items-center justify-between gap-3 border-t border-zinc-100 pt-3">
        <div className="flex min-w-0 flex-wrap gap-1.5">
          {ps.slice(0, 3).map(p => (
            <span key={p} className="truncate rounded-md bg-zinc-100 px-2 py-0.5 text-xs font-medium text-zinc-600">{p}</span>
          ))}
          {ps.length > 3 && <span className="rounded-md bg-zinc-100 px-2 py-0.5 text-xs text-zinc-500">+{ps.length - 3}</span>}
        </div>
        <span className="shrink-0 text-xs text-zinc-400">{hace(a.primera_vez)}</span>
      </div>
    </article>
  )
}

export function TarjetaEsqueleto() {
  return (
    <div className="animate-pulse rounded-2xl border border-zinc-200 p-4">
      <div className="h-5 w-32 rounded bg-zinc-200" />
      <div className="mt-2 h-4 w-3/4 rounded bg-zinc-100" />
      <div className="mt-4 h-4 w-1/2 rounded bg-zinc-100" />
      <div className="mt-4 h-5 w-24 rounded bg-zinc-100" />
    </div>
  )
}
