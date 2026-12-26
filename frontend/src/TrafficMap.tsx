
import {
  MapContainer,
  Polyline,
  CircleMarker,
  Popup,
} from 'react-leaflet'
import L from 'leaflet'

const roads: L.LatLngExpression[][] = [
  [[0, 0], [0, 1], [0, 2]],
  [[1, 0], [1, 1], [1, 2]],
  [[2, 0], [2, 1], [2, 2]],
  [[0, 0], [1, 0], [2, 0]],
  [[0, 1], [1, 1], [2, 1]],
  [[0, 2], [1, 2], [2, 2]],
]

const junctions = [
  [0, 0], [0, 1], [0, 2],
  [1, 0], [1, 1], [1, 2],
  [2, 0], [2, 1], [2, 2],
] as [number, number][]

function TrafficMap() {
  return (
    <MapContainer
      className="traffic-map"
      crs={L.CRS.Simple}
      center={[1, 1]}
      zoom={0}
      minZoom={-1}
      maxZoom={2}
      scrollWheelZoom={true}
    >
      {roads.map((road, index) => (
        <Polyline
          key={index}
          positions={road}
          pathOptions={{
            color: '#52677d',
            weight: 12,
            opacity: 0.8,
          }}
        />
      ))}

      {junctions.map((position, index) => (
        <CircleMarker
          key={index}
          center={position}
          radius={8}
          pathOptions={{
            color: '#42d9b9',
            fillColor: '#42d9b9',
            fillOpacity: 1,
          }}
        >
          <Popup>Road intersection</Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  )
}

export default TrafficMap
