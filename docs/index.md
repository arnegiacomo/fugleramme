# Fugleramme

A picture frame that listens to the birds outside, and shows them as hand-drawn illustrations from the 1800s.

<div class="home-actions" markdown>

[Live demo](https://fugleramme.arnegiacomo.dev)
[Make your own](#make-your-own)
[Already have a frame?](#already-have-a-frame)

</div>

<div class="home-photos" markdown>

![The e-ink frame standing in the sun on a wooden cabinet, showing a collage of birds](assets/home-frame.webp)
![The e-ink frame lying on a wooden table, showing three European Robins on a branch](assets/home-robins.webp)
![The e-ink frame on a windowsill, with a bird feeder on the glass behind it](assets/home-window.webp)
![The e-ink frame showing a single Eurasian Tree Sparrow, with its name and the time it was heard](assets/home-single.webp)
![The small e-ink frame in dark wood, standing by a window](assets/home-small.webp)
![The e-ink frame showing a collage with a numbered key of the names in Chinese](assets/home-names.webp)

</div>

## Live from my garden

<div class="home-demo" markdown>

<a href="https://fugleramme.arnegiacomo.dev"><img src="https://fugleramme.arnegiacomo.dev/cdn-cgi/image/width=1200,format=auto/collage.png" alt="A collage of the birds heard in my garden" width="1200" height="750" loading="lazy" referrerpolicy="no-referrer" onerror="this.onerror=null;this.src='assets/home-demo.webp'"></a>

<div markdown>

These are birds heard in my garden in Bergen, Norway. Click the picture to see the frame live, or have a look at [frames other people are running](showcase.md).

I have a [WWF poster by Axel Thorenfeldt](https://www.axelthorenfeldt.com/news/wwf-verdens-naturfonds-fugleskole) on my wall, and I wanted a version of it showing the actual birds in my garden. The idea of a live bird collage on an e-ink frame came from Teddy Warner's [AvianVisitors](https://theodore.net/projects/AvianVisitors/).

</div>

</div>

## How it works

[BirdNET-Go](https://github.com/tphakala/birdnet-go) listens to the microphone and recognises the birds. Fugleramme matches each one to an illustration from [its own collection](https://github.com/arnegiacomo/fugleramme/tree/main/assets/artwork/classic) and packs them onto a page, sized by body mass with the bigger ones toward the centre. It only redraws when the birds change.

Half the point of this project is showing off some amazing natural-history illustrations. Every bird is cut out by hand from a real plate, and none of the art is AI-generated.

With a mic, everything runs on your own hardware and works offline. If you don't have one, or there aren't many birds where you live, you can use a public [BirdWeather station](operations.md#using-birdweather-instead-of-birdnet-go) instead.

## Will it draw my birds?

So far there are over 2100 illustrations covering over 1300 species. Coverage is best across Europe, North America, Australia and northern Asia, and good in New Zealand, North Africa and East Asia. South Africa is catching up quickly, and more birds are added all the time. Pick your location in [Species coverage](species.md) to see which of your local birds are covered.

## Make your own

Fugleramme is free and open source, and you don't need an account or a subscription. I don't sell frames, but you can build one yourself or get a handy friend to help.

<div class="home-cards" markdown>

- **Just looking around**

    Have a look at [my frame](https://fugleramme.arnegiacomo.dev), or the [ones other people are running around the world](showcase.md).

- **Use a screen you have**

    Show the birds on a TV, a tablet, an old e-reader or your desktop. Fugleramme runs on a computer that's always on, like a Raspberry Pi, a VPS, a NAS or an old laptop. [Screens](screens.md) shows you how.

- **Build the frame**

    Put a Raspberry Pi and an e-ink panel in an IKEA frame, and add a mic. Done in an afternoon, with no soldering, and 3D printing is optional. The parts [cost](faq.md#what-does-it-cost) about €170-220 for a small frame or €380-450 for a big one. See [Hardware](hardware.md) for the full list.

</div>

## Docs

### Build the frame

- **[Hardware](hardware.md)** - the parts list with alternatives
- **[Mounting](mounting.md)** - mounting the panel and the Pi in an IKEA frame
- **[Install](install.md)** - from a blank SD card to a running frame
- **[Configuring BirdNET-Go](birdnetgo-config.md)** - the mic, your location, and avoiding incorrect detections
- **[Giving it as a gift](gift.md)** - a custom picture on the panel, and getting the frame ready for its new owner

### Use a screen you have

- **[Screens](screens.md)** - a browser, an HDMI screen, a TV or your desktop
- **[Container](container.md)** - running Fugleramme with Docker, or on [Proxmox](proxmox.md)
- **[fugleramme/clients](https://github.com/fugleramme/clients)** - programs and setups for other devices, made by the community

### Already have a frame?

- **[Display settings](display.md)** - modes, settings and names
- **[Wi-Fi](wifi.md)** - connecting the frame to Wi-Fi
- **[Operations](operations.md)** - buttons, updates, ports and authentication
- **[Troubleshooting](troubleshooting.md)** - symptom to cause
- **[FAQ](faq.md)** - frequently asked questions

## Contact

Questions and ideas about the project belong in [Discussions](https://github.com/arnegiacomo/fugleramme/discussions), and I'd love to see your frame there too. Bug reports are very welcome on [GitHub](https://github.com/arnegiacomo/fugleramme/issues). For anything else, you can reach me through [arnegiacomo.dev](https://arnegiacomo.dev/).

I also made [Fugle](https://fugle.arnegiacomo.dev), a daily bird-guessing game played on the same artwork.
