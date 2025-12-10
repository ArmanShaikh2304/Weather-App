from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

#  OpenWeather API details
OPENWEATHER_API_KEY = os.environ.get('OPENWEATHER_API_KEY', '00c51e0bc3a1e152293b64872e5bff85')
OPENWEATHER_BASE_URL = 'https://api.openweathermap.org/data/2.5'

#  Serve the frontend (index.html)
@app.route('/')
def index():
    project_root = os.path.dirname(os.path.abspath(__file__))
    template_dir = os.path.join(project_root, 'templates')
    return send_from_directory(template_dir, 'index.html')

# Weather API route
@app.route('/api/weather', methods=['GET'])
def get_weather():
    try:
        city = request.args.get('city')
        lat = request.args.get('lat')
        lon = request.args.get('lon')

        if not city and not (lat and lon):
            return jsonify({'error': 'Please provide either city name or coordinates'}), 400

        # Prepare parameters
        if city:
            current_params = {
                'q': city,
                'appid': OPENWEATHER_API_KEY,
                'units': 'metric'
            }
        else:
            current_params = {
                'lat': lat,
                'lon': lon,
                'appid': OPENWEATHER_API_KEY,
                'units': 'metric'
            }

        # Fetch current weather
        current_response = requests.get(f'{OPENWEATHER_BASE_URL}/weather', params=current_params)

        if current_response.status_code != 200:
            return jsonify({'error': current_response.json().get('message', 'City not found')}), current_response.status_code

        current_data = current_response.json()

        # Fetch forecast
        forecast_params = {
            'lat': current_data['coord']['lat'],
            'lon': current_data['coord']['lon'],
            'appid': OPENWEATHER_API_KEY,
            'units': 'metric',
            'exclude': 'minutely,hourly,alerts'
        }

        forecast_response = requests.get(f'{OPENWEATHER_BASE_URL}/onecall', params=forecast_params)

        if forecast_response.status_code != 200:
            # Fallback to 5-day forecast
            forecast_response = requests.get(f'{OPENWEATHER_BASE_URL}/forecast', params=forecast_params)
            forecast_data = process_5day_forecast(forecast_response.json())
        else:
            forecast_data = forecast_response.json()['daily'][1:8]

        # ✅ Return combined data
        return jsonify({
            'location': f"{current_data['name']}, {current_data['sys']['country']}",
            'current': {
                'temp': current_data['main']['temp'],
                'feels_like': current_data['main']['feels_like'],
                'humidity': current_data['main']['humidity'],
                'pressure': current_data['main']['pressure'],
                'wind_speed': current_data['wind']['speed'],
                'weather': current_data['weather']
            },
            'forecast': forecast_data
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ✅ Helper function for 7-day forecast
def process_5day_forecast(data):
    daily_data = {}
    for item in data['list']:
        date = datetime.fromtimestamp(item['dt']).date()
        if date not in daily_data:
            daily_data[date] = {
                'dt': item['dt'],
                'temp': {
                    'day': item['main']['temp'],
                    'min': item['main']['temp_min'],
                    'max': item['main']['temp_max']
                },
                'weather': item['weather']
            }
    return list(daily_data.values())[:7]

# ✅ Health check route
@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy'}), 200

# ✅ Run the app
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)

    #localhost:5001/api/weather?city=miraj