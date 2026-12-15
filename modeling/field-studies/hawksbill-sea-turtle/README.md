# Hawksbill sea turtle

Choose **Hawksbill sea turtle** on the home screen, or open `/#hawksbill-sea-turtle/layers`. This swimming *Eretmochelys imbricata* has a shell about 80 cm long. Each model unit represents 20 cm. The lesson has 64 selectable parts and 24 word cards across five layers.

## Try it

- Orbit above the turtle and count the five central scutes and the four pairs of lateral scutes. Compare their boundaries with the joints of the underlying bones.
- Peel away the shell and skin. The bones come next because the shell includes the expanded ribs. Follow the long fingers out to the end of a front flipper.
- Choose **Cutaway → Organs**. Set the opening to **43%** with a **22%** width and choose **Frame opening**. Lower the left lung’s opacity to see the vessels above the heart. For the best view of the heart itself, view the organs layer from below or isolate the heart.

```js
const turtle = window.hawksbillAtlas;
await turtle.ready;
turtle.cutaway("organs", 43, 22);
turtle.setPart("hawksbill.organs.left_lung", { opacity: 0.12 });
turtle.isolate("hawksbill.organs.heart");
turtle.isolate(null);
turtle.reset();
```

## Assets and regeneration

[Hawksbill sea turtle.blend](Hawksbill%20sea%20turtle.blend) contains the editable geometry, embedded textures, camera and lighting. [The game assets](../../../public/models/hawksbill-sea-turtle/) include the GLB at physical scale, a transparent 3840 × 2400 plate, a WebP home card and five individual layer previews. [study.json](study.json) supplies the part hierarchy, notes, camera settings and game targets.

Run these commands from the repository root with Blender 5.2 and Python with NumPy, SciPy and Pillow. The paint script writes intermediate maps under the ignored `modeling/maps/hawksbill/` directory. The studio reads the shared tissue textures packed in the frog master.

```sh
python3 modeling/field-studies/hawksbill-sea-turtle/paint.py
blender -b --factory-startup --python-exit-code 1 -P modeling/field-studies/hawksbill-sea-turtle/build.py
python3 modeling/field-studies/cards.py hawksbill-sea-turtle
```

The exterior uses a 4096 × 4096 atlas for the upper shell, with separate color, normal and roughness maps for the individual materials. Each scute curls down at the edge and overlaps its neighbor. The flipper skin, bones, tendons and nerves share the same twisted blade coordinates. The body, head, neck, flippers and tail have distinct fitting surfaces so that the rolled edges of the scutes cannot displace the organs.

## References and interpretation

The photographs served as visual references. The surface maps are generated locally. The internal anatomy is an educational reconstruction. Vessel branching, muscle groups, shell ossification and organ contours are simplified, and the colors distinguish the systems.

- [U.S. Fish and Wildlife Service species account](https://www.fws.gov/species/hawksbill-sea-turtle-eretmochelys-imbricata) and [Florida Fish and Wildlife Conservation Commission identification guide](https://myfwc.com/wildlifehabitats/profiles/reptiles/sea-turtles/hawksbill/) for feeding, scute arrangement, claws and head markings.
- [NOAA Flower Garden Banks dorsal photograph](https://flowergarden.noaa.gov/image_library/turtles/hawksbillturtlebackgps.jpg) and [Smithsonian specimen](https://ids.si.edu/ids/deliveryService/id/ark%3A/65665/m320232a879f4b4db687ff34de40792f16) for shell outline, relative head width, scute overlap and pigment streaks.
- [Smithsonian Ocean close-up](https://ocean.si.edu/sites/default/files/styles/facebook_twitter_card_image/public/2023-11/hawksbill_turtle.jpg.webp?itok=lp5B0nsA) and [frontal study](https://www.reefguide.org/pix/hawksbill30.jpg) for the projecting upper beak, chin, folded lids and facial scales.
- [Swimming hawksbill](https://reefguide.org/pix/hawksbill34.jpg) and [Don McLeish’s underside photograph for NOAA](https://www.boem.gov/sites/default/files/styles/max_2600x2600/public/images/hawksbill_turtle_-_don_mcleish_-_noaa.jpg?itok=u4iZywNc) for blade curvature, shoulder folds and the pale plastron.
- Jeanette Wyneken, [*The Anatomy of Sea Turtles*](https://repository.library.noaa.gov/view/noaa/8502), especially figures 41–42, 73–76, 91–93 and 112–120, for the skull, viscera, shell bones and swimming muscles.
