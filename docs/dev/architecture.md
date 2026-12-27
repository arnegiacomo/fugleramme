# Architecture and design

A technical overview of Fugleramme for people who want to contribute, or are curious. See how to run it and open PRs in [Contributing](https://github.com/arnegiacomo/fugleramme/blob/main/CONTRIBUTING.md).

Fugleramme is meant to be visual art, not a stats dashboard. It just draws the birds that have been heard, and BirdNET-Go/BirdWeather does the listening and the stats.

## The parts

[![USB and RTSP mics feed BirdNET-Go. Fugleramme gets the birds from BirdNET-Go or BirdWeather, and shows them on tablets, phones, computers, TVs, HDMI screens and e-ink panels, or in your own program](../assets/parts.svg)](../assets/parts.svg)

Fugleramme gets the birds from either BirdNET-Go or BirdWeather. BirdNET-Go can run on the same system as Fugleramme, or on another machine. You choose which screens to use, and can have several at once.

## From bird to picture

1. Check BirdNET-Go (or BirdWeather) for which birds have been heard within a given timeframe.
2. Skip anything that isn't a bird, and birds without artwork. The [display settings](../display.md) decide which of the rest to show.
3. Draw those birds. Steps 1 and 2 repeat every few seconds, but a new picture is only drawn when there's something new to show, like a new bird or a changed setting.
4. The e-ink panel and the web get [two separate pictures](../screens.md#two-pictures), in six colours and in full colour.

This is for the collage. The other [modes](../display.md#modes) show a single bird.

### Rendering pipeline

[![The birds are sized by body mass, packed with their names from the largest to the smallest, blended into the paper and given a border. The web picture is in full colour, the e-ink one in six colours](../assets/collage-steps.svg)](../assets/collage-steps.svg)

These steps run separately for each of the two pictures. Birds are packed by their outline, so they can sit close together without overlapping.

### Where the pictures go

[![The web picture goes to browsers, a Samsung Frame TV, the macOS wallpaper and e-readers through /collage.png, and to the admin page through /preview.png. The e-ink picture goes to the Inky, and to external panels through /frame.e6 and /frame.png](../assets/screens.svg)](../assets/screens.svg)

## Design principles

- **Beautiful** - it's art for your home, so how it looks comes first.
- **Intuitive** - you shouldn't have to be a developer to set it up or use it.
- **Simple** - less is better. Build for what's needed now, not what might be needed later.
- **Self-contained** - should run on off-the-shelf hardware that's easy to get, and fully offline with BirdNET-Go.
- **Robust** - should run for months without anyone having to fix it. If something fails, like the network, the last picture stays up until everything is back up.
- **Backwards compatible** - frames can update themselves, but the installer isn't rerun. New versions have to work with old settings and setups.
- **Extensible** - should be easy to build on top of. Anyone can make their own programs e.g. with the [endpoints](endpoints.md), without needing to change Fugleramme itself.
- **Not overfitted** - solve the general problem, not just one person's setup.
- **Easy to maintain** - I'm one person, so everything should be easy to read, replace and remove.
- **Calm** - an e-ink panel flashes for about half a minute when it redraws, so only do it when something has actually changed.
- **Lightweight** - it has to run on a Pi Zero 2 W or 3A+. (With BirdNET-Go on the same Pi, you need a Pi 4 or 5)

## Does my idea fit?

If it makes the page better, probably. Start a [discussion](https://github.com/arnegiacomo/fugleramme/discussions) first if it's something big. Programs for other devices go in [fugleramme/clients](https://github.com/fugleramme/clients).