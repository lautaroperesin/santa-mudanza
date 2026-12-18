import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { type Estado, cargarEstado, hace } from '../datos'

export default function Acerca({ onCerrar }: { onCerrar: () => void }) {
  const [estado, setEstado] = useState<Estado | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    cargarEstado().then(setEstado).catch(() => setError(true))
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') onCerrar() }
    addEventListener('keydown', esc)
    return () => removeEventListener('keydown', esc)
  }, [onCerrar])

  const fuentes = estado ? Object.entries(estado.portales).sort((a, b) => b[1].avisos - a[1].avisos) : []

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-zinc-950/40 sm:items-center sm:p-6 animate-[aparecer_.15s]"
         onClick={onCerrar}>
      <div role="dialog" aria-modal="true" aria-labelledby="acerca-titulo" onClick={e => e.stopPropagation()}
           className="relative max-h-[90dvh] w-full max-w-xl overflow-y-auto rounded-t-3xl bg-white p-6 shadow-2xl sm:rounded-3xl sm:p-8 animate-[subir_.2s_ease-out]">
        <button type="button" onClick={onCerrar} aria-label="Cerrar"
                className="absolute top-5 right-5 rounded-full bg-zinc-100 p-1.5 text-zinc-600 hover:bg-zinc-200">
          <X className="size-4" />
        </button>
        <h2 id="acerca-titulo" className="text-xl font-semibold tracking-tight">Acerca de Santa Mudanza</h2>
        <div className="mt-4 space-y-3 text-[15px] leading-relaxed text-zinc-600">
          <p>Santa Mudanza reúne en un solo lugar los departamentos y casas en alquiler en la ciudad de Santa Fe que publican
            inmobiliarias y portales. Se actualiza solo, varias veces por día.</p>
          <p><strong className="font-semibold text-zinc-900">Cada aviso enlaza a la publicación original</strong>, que es la
            fuente de verdad: precio, disponibilidad y condiciones se confirman ahí. Este sitio no copia fotos ni
            textos completos, no intermedia en el alquiler y no cobra comisiones.</p>
          <p>Algunos datos (dormitorios, barrio, ubicación) se infieren automáticamente y pueden tener errores. Los pines
            en <span className="font-medium text-amber-700">ámbar</span> tienen ubicación aproximada: el aviso no publica la
            dirección y se muestran en el centro de su barrio. Si el mismo inmueble aparece en varios sitios, se muestra una
            sola vez con todos los enlaces.</p>
        </div>

        <h3 className="mt-7 text-sm font-semibold tracking-wide text-zinc-500 uppercase">Fuentes</h3>
        {error && <p className="mt-2 text-sm text-zinc-500">No se pudo cargar el estado de las fuentes.</p>}
        {!estado && !error && <div className="mt-3 h-24 animate-pulse rounded-xl bg-zinc-100" />}
        {estado && (
          <>
            <ul className="mt-3 grid grid-cols-1 gap-x-6 sm:grid-cols-2">
              {fuentes.map(([nombre, e]) => (
                <li key={nombre} className="flex items-center justify-between border-b border-zinc-100 py-2 text-sm">
                  <span className={e.avisos ? 'text-zinc-700' : 'text-zinc-400'}>{nombre}</span>
                  <span className="tabular-nums text-zinc-500">{e.avisos}</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-zinc-500">
              Última actualización {hace(estado.actualizado)} · {estado.avisos_activos.toLocaleString('es-AR')} avisos activos,
              {' '}{estado.pines.toLocaleString('es-AR')} ubicados en el mapa.
            </p>
          </>
        )}

        <h3 className="mt-7 text-sm font-semibold tracking-wide text-zinc-500 uppercase">¿Sos una inmobiliaria?</h3>
        <p className="mt-2 text-[15px] leading-relaxed text-zinc-600">
          Si querés sumar tus propiedades, preferís que tus avisos no aparezcan o encontraste un dato
          incorrecto, escribinos a{' '}
          <a className="font-medium text-teal-700 underline underline-offset-4"
             href="mailto:lapsistemassj@gmail.com?subject=Santa%20Mudanza">lapsistemassj@gmail.com</a>{' '}
          y lo resolvemos a la brevedad.
        </p>
      </div>
    </div>
  )
}
