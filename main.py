from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import requests
import json
import uvicorn  

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/get-route")
async def get_route(
    start_lat: float = Form(...),
    start_lng: float = Form(...), 
    end_lat: float = Form(...),
    end_lng: float = Form(...)
):
    """Call OSRM API and return results with map path"""
    try:
        # Call OSRM API
        url = f"http://router.project-osrm.org/route/v1/driving/{start_lng},{start_lat};{end_lng},{end_lat}?overview=full&geometries=geojson"
        
        response = requests.get(url)
        data = response.json()
        
        if data['code'] == 'Ok':
            route = data['routes'][0]
            distance_km = round(route['distance'] / 1000, 2)
            duration_min = round(route['duration'] / 60, 2)
            coordinates = route['geometry']['coordinates']
            
            # Convert coordinates for Leaflet [lat, lng]
            route_coords = [[coord[1], coord[0]] for coord in coordinates]
            
            return HTMLResponse(f"""
            <div class="alert alert-success">
                <h4>✅ Route Found!</h4>
                <p><strong>Distance:</strong> {distance_km} km</p>
                <p><strong>Duration:</strong> {duration_min} minutes</p>
                <p><strong>From:</strong> {start_lat}, {start_lng}</p>
                <p><strong>To:</strong> {end_lat}, {end_lng}</p>
            </div>
            
            <script>
                console.log('Updating map with route...');
                
                // Clear previous route and markers
                if (window.routeLayer) {{
                    window.map.removeLayer(window.routeLayer);
                }}
                if (window.startMarker) {{
                    window.map.removeLayer(window.startMarker);
                }}
                if (window.endMarker) {{
                    window.map.removeLayer(window.endMarker);
                }}
                
                // Create route line
                window.routeLayer = L.polyline({json.dumps(route_coords)}, {{
                    color: '#007bff',
                    weight: 6,
                    opacity: 0.8,
                    smoothFactor: 1
                }}).addTo(window.map);
                
                // Create start marker
                window.startMarker = L.marker([{start_lat}, {start_lng}], {{
                    icon: L.divIcon({{
                        className: 'custom-div-icon',
                        html: '<div style="background-color: green; width: 12px; height: 12px; border-radius: 50%; border: 2px solid white;"></div>',
                        iconSize: [16, 16]
                    }})
                }}).addTo(window.map)
                .bindPopup('<b>📍 Start Point</b><br>' + [{start_lat}, {start_lng}]);
                
                // Create end marker  
                window.endMarker = L.marker([{end_lat}, {end_lng}], {{
                    icon: L.divIcon({{
                        className: 'custom-div-icon',
                        html: '<div style="background-color: red; width: 12px; height: 12px; border-radius: 50%; border: 2px solid white;"></div>',
                        iconSize: [16, 16]
                    }})
                }}).addTo(window.map)
                .bindPopup('<b>🎯 End Point</b><br>' + [{end_lat}, {end_lng}]);
                
                // Fit map to show entire route
                window.map.fitBounds(window.routeLayer.getBounds(), {{
                    padding: [20, 20]
                }});
                
                console.log('Map updated successfully!');
            </script>
            """)
        else:
            return HTMLResponse("<div class='alert alert-danger'> - No route found between these points</div>")
            
    except Exception as e:
        return HTMLResponse(f"<div class='alert alert-danger'> - Error: {str(e)}</div>")
    
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=6452)