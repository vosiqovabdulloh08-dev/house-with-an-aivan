# House with an aivan

A two-storey house with a garden in Tashkent that you can walk through in the browser. An *aivan* is a shaded porch on carved wooden columns, a traditional part of Uzbek homes.

Directed and made by Abdulloh.

**[Open the house](https://vosiqovabdulloh08-dev.github.io/house-with-an-aivan/)** (about 40 MB, so the first load takes a moment)

![The house from outside](preview/outside.jpg)

## What you can do

- Walk from the gate through the garden, around the pool, into every room, up the stairs and out to the terrace
- Take the remote from the coffee table and turn on the TV
- Look at the house from every side, or lift off the roof to see each floor
- Open the floor plans with sizes in millimetres

![Living room](preview/living-room.jpg)

![Garden and pool](preview/garden.jpg)

## Controls

| Key | Action |
|---|---|
| W A S D or arrows | Walk |
| Shift | Run |
| Mouse drag | Look around |
| E | Take the remote, turn the TV on or off |
| Q | Put the remote down |

On a phone, use the joystick to walk and drag the screen to look.

## Run it on your computer

You need [Node.js](https://nodejs.org).

```
npm install
npm run dev
```

- `npm test` checks that every room can be reached on foot
- `npm run build` builds the website into the `docs` folder

## How it is made

- `plan.mjs` holds the sizes of the house. The 3D model and the drawings both come from it.
- `blender/` has the scripts that build the model in Blender and calculate the light in advance (baking), so the page does not have to.
- `src/scene.js` shows the house with three.js. `src/walk.js` stops you walking through walls.
- `public/` has the finished model, the car and the light.

The buttons and text use React and GSAP.

## Credits

- Car: [Car Concept](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept) by Eric Chadwick, Darmstadt Graphics Group, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The mesh was simplified and the file compressed.
- Furniture, plants, textures and sky: [Poly Haven](https://polyhaven.com), CC0
- Title animation: [React Bits](https://reactbits.dev)

This is a concept, not a building project. Building it would need an engineer's calculations.
