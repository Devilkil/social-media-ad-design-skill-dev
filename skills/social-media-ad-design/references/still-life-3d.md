# 3D still life in Blender

For a world that is openly made: impossible scale, a model set, a brand that already looks like this. Not as a stand-in for a photograph people should believe (`art-direction.md` §8b). A picture generator can make such worlds too: name the material, the maker's hand and the light.

`scripts/blender_kit.py` runs inside Blender (free): `blender -b -P your_scene.py`. It has real glass, light and depth, paper, labels and rough surfaces.

**What made it believable:** printed things are paper, not decals (`paper()` lays a ticket, list or page on a curved book; a stamp printed into the page reads as real; `shoot(view="Standard")` keeps print colours, AgX greys them); light only from where the scene would have it (a fridge lights itself; `window()` throws evening sun with bar shadows on a wall or table); eye level at object height with straight verticals; bevels on every edge and bump on soft things; glass with wall thickness; a label that sits on the object instead of a logo in the corner; one sign that a person was there. `frame()` places the object on a pixel of your choice, so one scene gives every format its own composition; `mottle()` gives clay, plaster and paint their patches. Simple round and boxy objects work. Allow about eight tool calls: a draft at half size, a look, the finals. Don't try people, cloth, cutlery or hands; crumbs need five or more sizes or they look like beads.

`frame()` also tells you the pixel any point of the scene lands on, for words set live on top (`art-direction.md` §8).
