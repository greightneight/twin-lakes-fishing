# Saves the National Weather Service forecast for the lodge, so the page can still show weather and wind where it can't fetch it itself.
import json,pathlib,urllib.request as u
g=lambda x:json.load(u.urlopen(u.Request(x,headers={'User-Agent':'map-test/1.0'}),timeout=30))
h=g(g('https://api.weather.gov/points/46.80,-95.04')['properties']['forecastHourly'])['properties']
K=('startTime','shortForecast','temperature','probabilityOfPrecipitation','windSpeed','windDirection')
p=pathlib.Path(__file__).resolve().parent.parent/'app/look/sky.json';p.write_text(json.dumps(dict(at=h['generatedAt'],periods=[{k:q[k] for k in K} for q in h['periods']]),separators=(',',':')));print(h['generatedAt'],len(h['periods']))
