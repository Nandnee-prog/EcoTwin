import { useEffect, useState } from 'react'
import {
  MapContainer,
  Polyline,
  CircleMarker,
  Popup,
} from 'react-leaflet'

import L from 'leaflet'

const roads: L.LatLngExpression[][] = [
  [[0, 0], [0, 100], [0, 200]],
  [[100, 0], [100, 100], [100, 200]],
  [[200, 0], [200, 100], [200, 200]],
  [[0, 0], [100, 0], [200, 0]],
  [[0, 100], [100, 100], [200, 100]],
  [[0, 200], [100, 200], [200, 200]],
]

const junctions: [number, number][] = [
  [0, 0], [0, 100], [0, 200],
  [100, 0], [100, 100], [100, 200],
  [200, 0], [200, 100], [200, 200],
]

const vehicles: [number, number][] = [
  [0, 45],
  [100, 150],
  [200, 75],
  [55, 100],
  [150, 200],
]
const trafficLights = [
  { position: [0, 0] as [number, number], state: 'GREEN' },
  { position: [100, 100] as [number, number], state: 'RED' },
  { position: [200, 200] as [number, number], state: 'YELLOW' },
]
const emissionZones = [
  { position: [0, 100] as [number, number], level: 'HIGH' },
  { position: [100, 100] as [number, number], level: 'MEDIUM' },
  { position: [200, 100] as [number, number], level: 'LOW' },
]
function TrafficMap() {
    const [step, setStep] = useState(0)
    const [signalStep, setSignalStep] = useState(0)

  useEffect(() => {
    const timer = setInterval(() => {
      setStep((prev) => prev + 1)
    }, 500)

    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    const signalTimer = setInterval(() => {
      setSignalStep((prev) => (prev + 1) % 3)
    }, 3000)

    return () => clearInterval(signalTimer)
  }, [])

  return (
    <MapContainer
      className="traffic-map"
      crs={L.CRS.Simple}
      center={[100, 100]}
      zoom={4}
      minZoom={0}
      maxZoom={6}
      scrollWheelZoom={true}
    >
      {roads.map((road, index) => (
        <Polyline
          key={index}
          positions={road}
          pathOptions={{
            color: '#52677d',
            weight: 12,
            opacity: 0.9,
          }}
        />
      ))}

      {junctions.map((position, index) => (
        <CircleMarker
          key={index}
          center={position}
          radius={9}
          pathOptions={{
            color: '#42d9b9',
            fillColor: '#42d9b9',
            fillOpacity: 1,
          }}
        >
          <Popup>Junction {index + 1}</Popup>
        </CircleMarker>
      ))}

      {vehicles.map((position, index) => (
        <CircleMarker
          key={`vehicle-${index}`}
          center={
  index < 3
    ? [position[0], (position[1] + step * 5) % 200]
    : [(position[0] + step * 5) % 200, position[1]]
}
          radius={6}
          pathOptions={{
            color: '#ffb454',
            fillColor: '#ffb454',
            fillOpacity: 1,
          }}
        >
          <Popup>Vehicle {index + 1}</Popup>
        </CircleMarker>
      ))}
            {trafficLights.map((light, index) => (
        <CircleMarker
          key={`light-${index}`}
          center={light.position}
          radius={12}
          pathOptions={{
            color: '#ffffff',
            weight: 2,
            fillColor: ['#22c55e', '#facc15', '#ef4444'][
  (signalStep + index) % 3
],
            fillOpacity: 1,
          }}
        >
          <Popup>
  Traffic Light: {['GREEN', 'YELLOW', 'RED'][(signalStep + index) % 3]}
</Popup>
        </CircleMarker>
      ))}
            {emissionZones.map((zone, index) => (
        <CircleMarker
          key={`emission-${index}`}
          center={zone.position}
          radius={22}
          pathOptions={{
            color: 'transparent',
            fillColor:
              zone.level === 'HIGH'
                ? '#ef4444'
                : zone.level === 'MEDIUM'
                  ? '#facc15'
                  : '#22c55e',
            fillOpacity: 0.35,
          }}
        >
          <Popup>
            CO₂ Emission: {zone.level}
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  )
}

export default TrafficMap

