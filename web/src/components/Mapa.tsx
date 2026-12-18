import { useEffect, useRef } from 'react'
import {
  AttributionControl, GeoJSONSource, GeolocateControl, LngLatBounds, Map as MapLibre, Marker, NavigationControl, setWorkerUrl,
} from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
// MapLibre 6 busca su worker junto a su propio archivo, que al empaquetar deja de existir: se lo damos explícito
import urlWorker from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import type { FeatureCollection } from 'geojson'
import { type Aviso, precioCorto } from '../datos'

setWorkerUrl(urlWorker)

// Estilo vectorial libre y sin API key (OpenFreeMap, datos de OpenStreetMap)
const ESTILO = 'https://tiles.openfreemap.org/styles/positron'
const CENTRO: [number, number] = [-60.703, -31.634]
const ZOOM_MAX = 19
const ZOOM_MAX_GRUPOS = ZOOM_MAX - 1   // hasta acá se agrupan: los avisos en el mismo edificio nunca se separan

export type Limites = [oeste: number, sur: number, este: number, norte: number]
export type Enfoque = { tipo: 'aviso'; id: string; n: number } | { tipo: 'todos'; n: number }

interface Props {
  avisos: Aviso[]
  nuevos: Set<string>
  seleccionado: string | null
  resaltado: string | null
  enfoque: Enfoque | null
  onSeleccionar: (id: string | null) => void
  onGrupo: (ids: string[]) => void
  onMover: (l: Limites) => void
}

type Pin = { marker: Marker; el: HTMLButtonElement }

export default function Mapa(props: Props) {
  const { avisos, nuevos, seleccionado, resaltado, enfoque } = props
  const contenedor = useRef<HTMLDivElement>(null)
  const mapa = useRef<MapLibre | null>(null)
  const pines = useRef(new Map<string, Pin>())
  const porId = useRef(new Map<string, Aviso>())
  const estado = useRef({ seleccionado, resaltado, nuevos, props })
  estado.current = { seleccionado, resaltado, nuevos, props }

  // ------------------------------------------------------------ pines HTML (solo los avisos no agrupados)
  // El contenedor es del Marker (MapLibre le pone su clase y un transform para ubicarlo); la píldora va adentro
  const clases = (id: string, el: HTMLElement) => {
    const { seleccionado, resaltado } = estado.current
    el.classList.toggle('pin--hover', id === resaltado)
    el.classList.toggle('pin--sel', id === seleccionado)
    el.classList.toggle('pin--nuevo', estado.current.nuevos.has(id))
    el.parentElement!.style.zIndex = id === seleccionado ? '3' : id === resaltado ? '2' : ''
  }

  const crearPin = (m: MapLibre, a: Aviso): Pin => {
    const contenedor = document.createElement('div')
    const el = document.createElement('button')
    el.type = 'button'
    el.className = a.precision === 'barrio' ? 'pin pin--aprox' : 'pin'
    el.textContent = precioCorto(a)
    el.setAttribute('aria-label', `${precioCorto(a)} · ${a.titulo}`)
    el.addEventListener('click', e => { e.stopPropagation(); estado.current.props.onSeleccionar(a.id) })
    el.addEventListener('mouseenter', () => { el.classList.add('pin--hover'); contenedor.style.zIndex = '2' })
    el.addEventListener('mouseleave', () => clases(a.id, el))
    contenedor.append(el)
    clases(a.id, el)
    const marker = new Marker({ element: contenedor, anchor: 'center' }).setLngLat([a.lng, a.lat]).addTo(m)
    return { marker, el }
  }

  const sincronizarPines = () => {
    const m = mapa.current
    if (!m || !m.getSource('avisos') || !m.isSourceLoaded('avisos')) return
    const visibles = new Set<string>()
    for (const f of m.querySourceFeatures('avisos', { filter: ['!', ['has', 'point_count']] })) {
      const id = f.properties?.id as string
      if (!id || visibles.has(id) || !porId.current.has(id)) continue
      visibles.add(id)
      if (!pines.current.has(id)) pines.current.set(id, crearPin(m, porId.current.get(id)!))
    }
    // el seleccionado se muestra siempre, aunque a este zoom esté dentro de un grupo
    const sel = estado.current.seleccionado
    if (sel && porId.current.has(sel)) {
      visibles.add(sel)
      if (!pines.current.has(sel)) pines.current.set(sel, crearPin(m, porId.current.get(sel)!))
    }
    for (const [id, p] of pines.current) {
      if (!visibles.has(id)) { p.marker.remove(); pines.current.delete(id) }
    }
  }

  // ------------------------------------------------------------ creación del mapa
  useEffect(() => {
    const m = new MapLibre({
      container: contenedor.current!, style: ESTILO, center: CENTRO, zoom: 12.8, maxZoom: ZOOM_MAX,
      attributionControl: false, dragRotate: false, pitchWithRotate: false,
    })
    m.touchZoomRotate.disableRotation()
    m.addControl(new NavigationControl({ showCompass: false }), 'top-right')
    m.addControl(new GeolocateControl({ positionOptions: { enableHighAccuracy: true } }), 'top-right')
    m.addControl(new AttributionControl({ compact: true }), 'bottom-right')
    mapa.current = m

    const avisarLimites = () => {
      const b = m.getBounds()
      estado.current.props.onMover([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()])
    }

    m.on('load', () => {
      m.addSource('avisos', {
        type: 'geojson', data: geojson([...porId.current.values()]),
        cluster: true, clusterRadius: 52, clusterMaxZoom: ZOOM_MAX_GRUPOS,
      })
      m.addLayer({
        id: 'grupos-halo', type: 'circle', source: 'avisos', filter: ['has', 'point_count'],
        paint: {
          'circle-color': '#0d9488', 'circle-opacity': 0.18,
          'circle-radius': ['step', ['get', 'point_count'], 22, 10, 27, 40, 33, 120, 40],
        },
      })
      m.addLayer({
        id: 'grupos', type: 'circle', source: 'avisos', filter: ['has', 'point_count'],
        paint: {
          'circle-color': '#0f766e', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2,
          'circle-radius': ['step', ['get', 'point_count'], 15, 10, 19, 40, 24, 120, 29],
        },
      })
      m.addLayer({
        id: 'grupos-n', type: 'symbol', source: 'avisos', filter: ['has', 'point_count'],
        layout: { 'text-field': ['get', 'point_count_abbreviated'], 'text-font': ['Noto Sans Bold'], 'text-size': 13 },
        paint: { 'text-color': '#ffffff' },
      })

      m.on('click', 'grupos', async e => {
        const f = e.features?.[0]
        if (!f || f.geometry.type !== 'Point') return
        const fuente = m.getSource('avisos') as GeoJSONSource
        const idGrupo = f.properties!.cluster_id as number
        const zoom = await fuente.getClusterExpansionZoom(idGrupo)
        const centro = f.geometry.coordinates as [number, number]
        if (zoom > ZOOM_MAX_GRUPOS) {
          // mismo edificio o casi: no se pueden separar haciendo zoom, se listan
          const hojas = await fuente.getClusterLeaves(idGrupo, 200, 0)
          estado.current.props.onGrupo(hojas.map(h => h.properties!.id as string))
          m.easeTo({ center: centro, zoom: Math.max(m.getZoom(), 16) })
        } else {
          m.easeTo({ center: centro, zoom: zoom + 0.3 })
        }
      })
      m.on('mouseenter', 'grupos', () => { m.getCanvas().style.cursor = 'pointer' })
      m.on('mouseleave', 'grupos', () => { m.getCanvas().style.cursor = '' })
      m.on('click', e => {
        if (!m.queryRenderedFeatures(e.point, { layers: ['grupos'] }).length) estado.current.props.onSeleccionar(null)
      })
      m.on('render', sincronizarPines)
      m.on('moveend', avisarLimites)
      avisarLimites()
    })

    const ro = new ResizeObserver(() => m.resize())
    ro.observe(contenedor.current!)
    return () => { ro.disconnect(); m.remove(); mapa.current = null; pines.current.clear() }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // ------------------------------------------------------------ datos filtrados
  useEffect(() => {
    porId.current = new Map(avisos.map(a => [a.id, a]))
    const fuente = mapa.current?.getSource('avisos') as GeoJSONSource | undefined
    fuente?.setData(geojson(avisos))
    // los pines de avisos que ya no pasan el filtro se van en la próxima sincronización
    for (const [id, p] of pines.current) {
      if (!porId.current.has(id)) { p.marker.remove(); pines.current.delete(id) }
    }
  }, [avisos])

  // ------------------------------------------------------------ selección y resaltado
  useEffect(() => {
    for (const [id, p] of pines.current) clases(id, p.el)
    sincronizarPines()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seleccionado, resaltado, nuevos])

  // ------------------------------------------------------------ mover la cámara a pedido
  useEffect(() => {
    const m = mapa.current
    if (!m || !enfoque) return
    m.resize()  // en el celular el mapa recién se vuelve a mostrar (venía de la lista) y todavía tiene el tamaño viejo
    if (enfoque.tipo === 'aviso') {
      const a = porId.current.get(enfoque.id)
      // corrido para que no lo tape la ficha (a la izquierda en escritorio, abajo en el celular)
      const desplazamiento: [number, number] = innerWidth >= 640 ? [190, -30] : [0, -innerHeight * 0.22]
      if (a) m.flyTo({ center: [a.lng, a.lat], zoom: Math.max(m.getZoom(), 15.5), speed: 1.6, offset: desplazamiento })
    } else if (avisos.length) {
      const b = new LngLatBounds()
      for (const a of avisos) b.extend([a.lng, a.lat])
      m.fitBounds(b, { padding: 60, maxZoom: 15, duration: 800 })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enfoque])

  return <div ref={contenedor} className="h-full w-full" role="region" aria-label="Mapa de avisos" />
}

function geojson(avisos: Aviso[]): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: avisos.map(a => ({
      type: 'Feature', properties: { id: a.id }, geometry: { type: 'Point', coordinates: [a.lng, a.lat] },
    })),
  }
}
