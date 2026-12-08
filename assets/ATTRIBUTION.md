# Attribution and licensing

## BirdNET scientific-name aliases

`birdnet_aliases.json` is an unmodified copy of the compiled
[`build/aliases.json`](https://github.com/tphakala/openfauna/blob/main/build/aliases.json)
from [OpenFauna](https://github.com/tphakala/openfauna) by
[tphakala](https://github.com/tphakala). It maps legacy BirdNET v2.4 scientific
names to their canonical taxa, allowing Fugleramme to find artwork curated under
either name.

OpenFauna licenses this data under
[Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/).
The alias-map data in this repository is therefore available under CC BY-SA 4.0.

## Bird labels

`bird_labels.txt` lists every bird among the labels of BirdNET v2.4
(`birdnet_labels_v2.4.txt`),
[BirdNET+ v3.0](https://huggingface.co/tphakala/BirdNET-Plus-V3.0) and
[Perch v2](https://huggingface.co/tphakala/Perch-v2-Models), the newer two as
[BirdNET-Go](https://github.com/tphakala/birdnet-go) downloads them, with their
English name and class from `taxonomy.csv` in
[BirdNET-Geomodel](https://huggingface.co/tphakala/BirdNET-Geomodel). Those
three repositories are licensed under
[Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).

`birdnet_labels_v2.4.txt` is BirdNET v2.4's English label list, as
[BirdNET-Go](https://github.com/tphakala/birdnet-go) ships it, from
[BirdNET-Analyzer](https://github.com/birdnet-team/BirdNET-Analyzer) by the
Cornell Lab of Ornithology and Chemnitz University of Technology. BirdNET v2.4
is licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

## Kiosk icons

`src/fugleramme/web/static/apple-touch-icon.png`, `icon-512.png` and
`favicon.png` are cut from the Eurasian nuthatch plate in *Svenska Fåglar* by
the von Wright brothers, in
[rawpixel's scan on Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Bird_illustration_from_Svenska_F%C3%A5glar_(Swedish_Birds)_by_the_von_Wright_brothers_from_rawpixel%27s_original_edition_of_the_publication_00140.jpg),
licensed under
[Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/).
They are cropped, with the scan's paper levelled and laid on the kiosk's paper,
and the favicon has rounded corners. The icons are therefore available under
CC BY-SA 4.0.
