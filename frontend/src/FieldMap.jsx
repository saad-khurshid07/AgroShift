import {useStill} from './motion.ts';
import { useEffect, useMemo, useRef } from 'react';
import { useText } from './shared.jsx';
import { divIcon } from 'leaflet';
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';

const marker = divIcon({
  className: 'field-map-marker',
  html: '<span></span>',
  iconSize: [24, 24],
  iconAnchor: [12, 24],
});

function MapInteraction({ location, onSelect }) {
  const map = useMap();
  const still=useStill();
  const lat=location?.[0],lng=location?.[1];
  const label = useText()('Field location map');
  useEffect(() => {
    map.getContainer().setAttribute('aria-label', label);
    map.getContainer().setAttribute('role', 'region');
  }, [map, label]);
  useMapEvents({
    click: ({ latlng }) => onSelect([latlng.lat, latlng.wrap().lng]),
  });
  useEffect(() => {
    if(lat==null||lng==null)return;
    const target=[Number(lat),Number(lng)];
    if(map.distance(map.getCenter(),target)>50){
      map.stop();
      if(still)map.setView(target,Math.max(12,map.getZoom()),{animate:false});
      else map.flyTo(target,Math.max(12,map.getZoom()),{duration:.65});
    }
  },[map,lat,lng,still]);
  return null;
}

export default function FieldMap({ location, satellite, onSelect }) {
  const label = useText()('Edit field coordinates');
  const still=useStill();
  const markerRef = useRef(null);
  const events = useMemo(() => ({
    keydown({ originalEvent }) {
      if (['Enter', ' '].includes(originalEvent.key)) {
        originalEvent.preventDefault();
        originalEvent.stopPropagation();
        document.getElementById('field-latitude')?.focus();
      }
    },
    click() { document.getElementById('field-latitude')?.focus(); },
    dragend() {
      const { lat, lng } = markerRef.current.getLatLng().wrap();
      onSelect([lat, lng]);
    },
  }), [onSelect]);
  const valid = location?.every((part) => part!=null && String(part).trim() !== '' && Number.isFinite(Number(part))) &&
    Math.abs(Number(location[0])) <= 90 && Math.abs(Number(location[1])) <= 180;
  const point = valid ? location : null;
  return (
    <MapContainer key={String(still)} zoomAnimation={!still} fadeAnimation={!still} markerZoomAnimation={!still} center={[31.42, 73.08]} zoom={9} aria-label="Field location map">
      {satellite ? (
        <TileLayer key="esri" url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
          attribution="Tiles &copy; Esri &mdash; Esri, Maxar, Earthstar Geographics and the GIS User Community" />
      ) : (
        <TileLayer key="osm" url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution={'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'} />
      )}
      <MapInteraction location={point} onSelect={onSelect} />
      {point && <Marker key={label+point.join(',')} title={label} position={point} icon={marker} ref={markerRef} eventHandlers={events} draggable />}
    </MapContainer>
  );
}
