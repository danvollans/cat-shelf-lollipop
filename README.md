# Lollipop

A small candy dragon for [cat shelf](https://github.com/danvollans/cat-shelf). Lollipop hovers over the shelf, flies from one to the next, blows bubbles and small puffs of fire, does backflips in the air, summons crystals, and curls up to sleep like a cat.

## Use Lollipop

Download `lollipop.character` from the releases of this repository. In the desktop widget, on Windows or Mac, choose **Character > Load a module...** in the menu of the cat's head and pick the file. For the projector and everything else, see [Load a character module](https://github.com/danvollans/cat-shelf/blob/main/wiki/modules.md).

With voice control on, say "hey lollipop" and then "blow bubbles", "breathe fire", "do a backflip", "show me your crystals", "fly around" or "go to sleep".

To hang the commands on a wall, print `lollipop-poster.pdf` from the same release, in color at "Actual size" (US Letter). Releases up to 1.0.0 don't have it yet.

## Change Lollipop, or make your own

Everything about Lollipop is in this repository, and there is no 3D model file: `render/lollipop_rig.py` builds the dragon from simple shapes. Fork it to make a character of your own: [Making a new character](https://github.com/danvollans/cat-shelf/blob/main/wiki/new-character.md) goes through it step by step.

| File | What is in it |
| --- | --- |
| `module/character.json` | The name and what you can say |
| `module/character.py` | What needs more than pictures: flying to another shelf, waking up |
| `poster.json` | What is on the page of voice commands, where the words or pictures chosen by the build are not the best |
| `render/lollipop_rig.py` | The look |
| `render/lollipop_clips.py` | The moves |
| `render/fx.py` | The bubbles, the fire and the sparkles |

```bash
./build.sh --draft      # small pictures, for a quick look
./build.sh              # full size
./build.sh --draft --only bubbles      # draw one move again, and keep the rest
```

They make `build/lollipop-poster.pdf`, the page with the voice commands, and `build/lollipop.character`, called after the `mode` in `character.json`, and try every move in cat shelf. Drag the file onto cat shelf's test window (`tryout.command`) to try it.

## Publish a version

On GitHub, go to **Actions > Build > Run workflow** and type a version number, such as `1.0.0`. GitHub draws the pictures, or takes them from an earlier run of the last 30 days if nothing about the drawing has changed, tries every move in cat shelf, and publishes `lollipop.character` and `lollipop-poster.pdf` as a release. Cat shelf itself does not have to be built again.

## Get fixes from cat shelf

The steps of the build are in [cat shelf](https://github.com/danvollans/cat-shelf/tree/main/character-kit), and every build takes them from its `main` as it is then. So to rebuild Lollipop with the newest fixes, run the workflow above with the next version number. [When that is needed](https://github.com/danvollans/cat-shelf/blob/main/wiki/new-character.md#fixes-from-cat-shelf) is in the wiki.

## License

[MIT](LICENSE.md): reuse and change it as you like, and keep the copyright notice.

The build started as a copy of [Zap](https://github.com/danvollans/cat-shelf-zap)'s.
