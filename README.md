# Memphis After Dark

An interactive 3D portrait of the Memphis riverfront, from sunset to the first light of morning.

**Status** · The first interactive build runs and is still in progress. [docs/OPEN.md](docs/OPEN.md) lists what is unfinished or wrong. [docs/NEXT.md](docs/NEXT.md) says what to do next, step by step.

![The Hernando de Soto Bridge at blue hour, with a towboat passing beneath](docs/pictures/opening.jpg)

## Run it

```sh
npm install
npm run dev      # http://localhost:5173
npm test         # unit tests
npm run build    # static files in dist/, ready for Vercel or any other static host
```

Everything the scene needs is in `public/data`. There is no server and no API key. Every sound is computed in the browser, and nothing is recorded: M turns it on.

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · How the program is put together
- [docs/DATA.md](docs/DATA.md) · What the data files hold and which script writes them
- [docs/SOURCES.md](docs/SOURCES.md) · Sources, dates, licences, and what is observed, reconstructed or simulated
- [pipeline/](pipeline/README.md) · The scripts that turn public data into those files

## One night on the Mississippi

The opening shot starts low over the water at blue hour. A towboat pushes a string of barges beneath the twin arches of the Hernando de Soto Bridge. As the camera climbs, the Pyramid, Mud Island and downtown come into view. The first test is simple. Would someone from Memphis recognize the city before a single label appears?

The first release will focus on the stretch of river between the M Bridge and the Harahan Bridge, including the downtown bluff, Wolf River Harbor and Tom Lee Park. The goal is to make a small part of the city worth exploring up close.

## The first visit

- **Watch** a short continuous flyover. Take control at any point without a jump in the camera.
- **Explore** the riverfront by touch or mouse. Follow the tow, cross the bridge with traffic or settle at the water’s edge.
- **Move through time** from dusk to dawn. Streetlights come on, traffic thins and the bridge lights break across the moving river. Drag the clock back and see the same moment again.

The experience should open directly into the scene on a phone or desktop browser. A shareable view should bring another visitor to the same place and time.

## Geography and simulation

Start with the river’s actual shape, the street grid, building footprints and bridge alignments. Check the skyline from both banks. Keep a record of sources, dates, reuse terms and any geometry reconstructed by hand.

Traffic, vessels and lighting sequences are simulated unless a dated observation is identified. The core scene should run from bundled assets without live services or personal API keys.

### Starting references

These are research leads for the first build. The list of data and assets used in the finished scene will accompany the implementation.

- [Memphis Open Data Hub](https://data.memphistn.gov/) · City maps and datasets
- [OpenStreetMap](https://www.openstreetmap.org/copyright) · Map data, attribution and licensing
- [Memphis River Parks Partnership](https://www.memphisriverparks.org/tom-lee) · Tom Lee Park and the river’s edge
- [Mighty Lights](https://www.memphistravel.com/trip-ideas/mighty-lights) · Bridge lighting and viewpoints

## What a preview should demonstrate

Show the same stretch of water at dusk, midnight and dawn. Include an uninterrupted camera move, a change of direction on the clock and a return to the opening view. Check the experience in portrait and landscape, with touch controls and reduced motion. Report the device or browser used for each performance measurement and distinguish emulation from a physical phone.
