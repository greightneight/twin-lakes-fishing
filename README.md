# Twin Lakes fishing map

A 3D fishing map and catch log for the Twin Lakes near Menahga, Minnesota. It runs in a web browser and as an iPhone app that works with no signal.

<p>
<img src="screenshots/map.png" width="240" alt="3D map of Lower Twin and Upper Twin with depth lines">
<img src="screenshots/plan.png" width="240" alt="Plan page with times and spots for a day">
<img src="screenshots/fish.png" width="240" alt="Map with likely walleye water highlighted">
</p>

## What it does

- **Map:** real shorelines and depth lines, drawn in 3D. Covers the Twins, Bill, Stocking, Spirit, Blueberry, Hinds, Lord and the Shell River.
- **Plan a day:** pick a date, a fish and what you're fishing from. It suggests times and spots from sun, season, wind and forecast, and labels what is a guess.
- **Log a catch:** one big button saves the time and place. Add the kind, length and a photo later.
- **Replay:** GPS draws your trail, and you can play the day back on the map.
- **Safety:** weather warnings and a page of state fishing rules.

## How it's built

- The map is one web page, `app/look/index.html`, drawn with WebGL2 and no libraries.
- The iPhone app in `iphone/` is Swift. It holds the same page and adds GPS with the screen off, photos and daily backups.
- The Python scripts in `map-tools/` turned public data into the map files. They're here to read: they need large downloads that aren't included.

I built this with [Claude Code](https://claude.com/claude-code).

## Try it

On a Mac, download the project and double-click `start.command`. If macOS blocks it, run this in the project folder instead, then open `http://localhost:8790/look/`:

```bash
python3 -m http.server 8790 --bind 127.0.0.1 --directory app
```

For iPhone, follow [iphone/README.md](iphone/README.md). You need a Mac with Xcode.

## What isn't proven

- The iPhone app has run on a simulated iPhone, not yet on a real one.
- Fish depths and spots are mostly guesses from studies, state surveys and local reports. Nobody has checked them against real catches yet.
- Many state depth surveys are decades old. One-foot lines are estimates between the surveyed ones. **Don't use this map to navigate.**
- The rules page follows the state's 2026 book. Check the current rules before you fish.

## Where the data comes from

| What | Source |
|---|---|
| Shorelines, depths, plants, fish surveys, ramps | Minnesota Department of Natural Resources, © at mndnr.gov/copyright |
| Roads, some docks | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License |
| Aerial photo | USDA National Agriculture Imagery Program |
| Hills, river names | US Geological Survey |
| Land cover | National Land Cover Database |
| Trees | US Forest Service |
| Buildings | FEMA USA Structures |
| Forecast and warnings | National Weather Service |

This is a personal project. None of these agencies made or endorsed it.

## Using it

You're welcome to look around, download it and run it for yourself. I'm not taking changes or requests. See [LICENSE.md](LICENSE.md).
