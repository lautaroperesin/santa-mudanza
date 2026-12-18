import { type ReactNode, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { ChevronDown, X } from 'lucide-react'

interface Props {
  etiqueta: ReactNode
  activo?: boolean
  titulo: string
  ancho?: number
  children: ReactNode
  pie?: (cerrar: () => void) => ReactNode
}

const esMovil = () => matchMedia('(max-width: 640px)').matches

/** Píldora que abre un panel. El panel va en un portal (la barra de filtros scrollea en horizontal y lo recortaría);
 *  en pantallas chicas se muestra como hoja inferior. */
export default function Desplegable({ etiqueta, activo, titulo, ancho = 340, children, pie }: Props) {
  const [abierto, setAbierto] = useState(false)
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null)
  const boton = useRef<HTMLButtonElement>(null)
  const panel = useRef<HTMLDivElement>(null)
  const cerrar = () => setAbierto(false)

  useLayoutEffect(() => {
    if (!abierto || !boton.current) return
    const ubicar = () => {
      const r = boton.current!.getBoundingClientRect()
      setPos({ top: r.bottom + 8, left: Math.max(8, Math.min(r.left, innerWidth - ancho - 8)) })
    }
    ubicar()
    addEventListener('resize', ubicar)
    return () => removeEventListener('resize', ubicar)
  }, [abierto, ancho])

  useEffect(() => {
    if (!abierto) return
    const fuera = (e: PointerEvent) => {
      const t = e.target as Node
      if (!panel.current?.contains(t) && !boton.current?.contains(t)) cerrar()
    }
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') { cerrar(); boton.current?.focus() } }
    document.addEventListener('pointerdown', fuera)
    document.addEventListener('keydown', esc)
    return () => { document.removeEventListener('pointerdown', fuera); document.removeEventListener('keydown', esc) }
  }, [abierto])

  const movil = abierto && esMovil()

  return (
    <>
      <button
        ref={boton}
        type="button"
        aria-expanded={abierto}
        onClick={() => setAbierto(a => !a)}
        className={`flex h-9 shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-sm font-medium transition
          ${activo ? 'border-zinc-900 bg-zinc-900 text-white hover:bg-zinc-800'
                   : 'border-zinc-200 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-50'}`}
      >
        {etiqueta}
        <ChevronDown className={`size-3.5 transition ${abierto ? 'rotate-180' : ''} ${activo ? 'opacity-70' : 'opacity-50'}`} />
      </button>
      {abierto && createPortal(
        <>
          {movil && <div className="fixed inset-0 z-40 bg-zinc-950/40 animate-[aparecer_.15s]" />}
          <div
            ref={panel}
            role="dialog"
            aria-label={titulo}
            style={movil ? undefined : { top: pos?.top ?? -9999, left: pos?.left ?? 0, width: ancho }}
            className={movil
              ? 'fixed inset-x-0 bottom-0 z-50 max-h-[85dvh] overflow-y-auto rounded-t-3xl bg-white pb-[env(safe-area-inset-bottom)] shadow-2xl animate-[subir_.2s_ease-out]'
              : 'fixed z-50 max-h-[70vh] overflow-y-auto rounded-2xl border border-zinc-200 bg-white shadow-xl shadow-zinc-900/10 animate-[aparecer_.12s]'}
          >
            <div className="sticky top-0 z-10 flex items-center justify-between bg-white px-5 pt-4 pb-2">
              <h3 className="text-[15px] font-semibold">{titulo}</h3>
              <button type="button" onClick={cerrar} className="-mr-2 rounded-full p-1.5 text-zinc-500 hover:bg-zinc-100" aria-label="Cerrar">
                <X className="size-4" />
              </button>
            </div>
            <div className="px-5 pb-4">{children}</div>
            {pie && <div className="sticky bottom-0 border-t border-zinc-100 bg-white px-5 py-3">{pie(cerrar)}</div>}
          </div>
        </>,
        document.body,
      )}
    </>
  )
}
