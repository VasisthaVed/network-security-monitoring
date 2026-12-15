import React, { useEffect, useRef } from 'react';
import { Box } from '@mui/material';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// Fix for default marker icons in webpack
import icon from 'leaflet/dist/images/marker-icon.png';
import iconShadow from 'leaflet/dist/images/marker-shadow.png';

let DefaultIcon = L.icon({
  iconUrl: icon,
  shadowUrl: iconShadow,
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41]
});

L.Marker.prototype.options.icon = DefaultIcon;

const ThreatMap = () => {
  const mapContainer = useRef(null);
  const map = useRef(null);
  const markers = useRef([]);

  useEffect(() => {
    if (map.current) return; // Initialize map only once

    // Initialize map
    map.current = L.map(mapContainer.current, {
      center: [20, 0],
      zoom: 2,
      minZoom: 2,
      maxZoom: 10,
      zoomControl: false,
    });

    // Add tile layer (OpenStreetMap)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      noWrap: true,
    }).addTo(map.current);

    // Add zoom control
    L.control.zoom({
      position: 'topright'
    }).addTo(map.current);

    // Sample threat data (latitude, longitude, severity)
    const threatData = [
      { lat: 40.7128, lng: -74.0060, severity: 'high' },   // New York
      { lat: 51.5074, lng: -0.1278, severity: 'medium' },  // London
      { lat: 35.6762, lng: 139.6503, severity: 'high' },   // Tokyo
      { lat: 48.8566, lng: 2.3522, severity: 'low' },      // Paris
      { lat: 55.7558, lng: 37.6173, severity: 'high' },    // Moscow
      { lat: 19.4326, lng: -99.1332, severity: 'medium' }, // Mexico City
      { lat: -33.8688, lng: 151.2093, severity: 'low' },   // Sydney
      { lat: 39.9042, lng: 116.4074, severity: 'high' },   // Beijing
    ];

    // Add threat markers
    markers.current = threatData.map(threat => {
      const color = threat.severity === 'high' ? 'red' : 
                   threat.severity === 'medium' ? 'orange' : 'yellow';
      
      return L.circleMarker(
        [threat.lat, threat.lng],
        {
          radius: 8,
          fillColor: color,
          color: '#000', 
          weight: 1,
          opacity: 1,
          fillOpacity: 0.8
        }
      ).addTo(map.current);
    });

    // Fit map to bounds of all markers
    if (markers.current.length > 0) {
      const group = new L.featureGroup(markers.current);
      map.current.fitBounds(group.getBounds().pad(0.2));
    }

    // Cleanup function
    return () => {
      if (map.current) {
        map.current.remove();
        map.current = null;
      }
    };
  }, []);

  return (
    <Box
      ref={mapContainer}
      sx={{
        height: 250,
        width: '100%',
        borderRadius: 1,
        overflow: 'hidden',
        border: '1px solid',
        borderColor: 'divider',
      }}
    />
  );
};

export default ThreatMap;
