"""Style-folder selection: discovery, resolution of a saved selection against
what's on disk, a species' variants (and the empty page's perches) within the
active style, and the manifest naming the plate each file was cut from."""

from __future__ import annotations

import json
import os

import pytest

from fugleramme.names import (
    BIRDS,
    INSTALLED,
    MANIFEST,
    PERCHES,
    STYLE_SPEC,
    StyleSpec,
    artwork_in,
    available_styles,
    drawable_keys,
    image_for,
    licence_of,
    origin_of,
    perch_regions,
    perches_for,
    resolve,
    source_of,
    style_spec,
    variants_for,
)


def _make(images_dir, style, *stems):
    d = images_dir / style / BIRDS
    d.mkdir(parents=True, exist_ok=True)
    for stem in stems:
        (d / f"{stem}.png").write_bytes(b"x")


def test_available_styles_lists_only_folders(tmp_path):
    _make(tmp_path, "classic", "turdus-merula")
    _make(tmp_path, "custom", "turdus-merula")
    (tmp_path / "ATTRIBUTION.md").write_text("x")
    assert list(available_styles(tmp_path, tmp_path / "data")) == ["classic", "custom"]


def test_an_empty_style_is_not_offered(tmp_path):
    # A `custom/` waiting to be filled must not be selectable - it would blank the frame.
    data = tmp_path / "data"
    _make(tmp_path, "classic", "turdus-merula")
    (tmp_path / "custom").mkdir()
    (tmp_path / "custom" / "README.md").write_text("drop art here")
    assert list(available_styles(tmp_path, data)) == ["classic"]

    # Perches alone are not a style either: there would be no birds to draw.
    (tmp_path / "custom" / PERCHES).mkdir()
    (tmp_path / "custom" / PERCHES / "birch-twig.png").write_bytes(b"x")
    assert list(available_styles(tmp_path, data)) == ["classic"]

    # Nor does it hide the one of that name in the data folder.
    _make(data / INSTALLED, "custom", "corvus-corax")
    assert available_styles(tmp_path, data)["custom"] == data / INSTALLED / "custom"

    _make(tmp_path, "custom", "corvus-corax")
    assert available_styles(tmp_path, data)["custom"] == tmp_path / "custom"


def test_an_installed_style_is_never_the_default(tmp_path):
    shipped, data = tmp_path / "shipped", tmp_path / "data"
    _make(shipped, "classic", "turdus-merula")
    _make(data / INSTALLED, "aquarelle", "turdus-merula")  # sorts before classic
    _make(data / INSTALLED, "classic", "turdus-merula")
    styles = available_styles(shipped, data)
    assert list(styles.items()) == [
        ("classic", shipped / "classic"),
        ("aquarelle", data / INSTALLED / "aquarelle"),
    ]
    assert resolve("", styles) == "classic"
    assert resolve("aquarelle", styles) == "aquarelle"


def test_resolve_empty_or_stale_falls_back_to_the_first_present(tmp_path):
    styles = {"classic": tmp_path / "classic", "custom": tmp_path / "custom"}
    assert resolve("", styles) == "classic"  # unset -> first present
    assert resolve("ghost", styles) == "classic"  # renamed away -> first present
    assert resolve("custom", styles) == "custom"  # honoured


def test_resolve_is_empty_with_no_artwork_at_all():
    assert resolve("classic", {}) == ""


def test_variants_are_the_styles_own_numbered_files(tmp_path):
    _make(tmp_path, "classic", "turdus-merula", "turdus-merula-2", "turdus-merula-3")
    _make(tmp_path, "custom", "turdus-merula")
    assert [p.stem for p in variants_for("Turdus merula", tmp_path / "classic")] == [
        "turdus-merula",
        "turdus-merula-2",
        "turdus-merula-3",
    ]
    # No union across styles: only the active one is drawn from.
    assert [p.stem for p in variants_for("Turdus merula", tmp_path / "custom")] == ["turdus-merula"]
    assert variants_for("Turdus merula", None) == []


def test_a_bird_is_found_however_its_name_is_written(tmp_path):
    """Counted and drawn alike. The tests run on Macs too, where capitals do not matter
    on disk, so the spaces are what tell the two apart there."""
    _make(tmp_path, "custom", "Turdus merula", "turdus merula 2", "Corvus-corax")
    style = tmp_path / "custom"
    assert [p.stem for p in variants_for("Turdus merula", style)] == [
        "Turdus merula",
        "turdus merula 2",
    ]
    assert [p.name for p in variants_for("Corvus corax", style)] == ["Corvus-corax.png"]
    assert drawable_keys(style) == {"turdus-merula", "corvus-corax"}
    # The name the format asks for wins, over a WebP too.
    _make(tmp_path, "custom", "turdus-merula")
    (style / "birds" / "Turdus merula.webp").write_bytes(b"x")
    assert variants_for("Turdus merula", style)[0].name == "turdus-merula.png"


def test_a_hidden_file_is_not_artwork(tmp_path):
    _make(tmp_path, "custom", "turdus-merula", "._turdus-merula", "._corvus-corax")
    (tmp_path / "custom" / PERCHES).mkdir()
    (tmp_path / "custom" / PERCHES / "._oak.png").write_bytes(b"x")
    assert [p.stem for p in artwork_in(tmp_path / "custom" / "birds")] == ["turdus-merula"]
    assert perches_for(tmp_path / "custom") == []


def test_variants_exclude_a_hybrid_file(tmp_path):
    _make(tmp_path, "classic", "tetrao-urogallus", "tetrao-urogallus-x-lagopus-lagopus")
    assert [p.stem for p in variants_for("Tetrao urogallus", tmp_path / "classic")] == [
        "tetrao-urogallus"
    ]


def test_variants_reach_back_to_the_birdnet_label(tmp_path):
    # Artwork is curated under BirdNET's frozen label; the detector reports the
    # current name. Either spelling has to find the plate.
    _make(tmp_path, "classic", "corvus-monedula", "corvus-monedula-2")
    for reported in ("Corvus monedula", "Coloeus monedula"):
        assert [p.stem for p in variants_for(reported, tmp_path / "classic")] == [
            "corvus-monedula",
            "corvus-monedula-2",
        ]


def test_variants_merge_both_spellings_when_each_has_artwork(tmp_path):
    # A plate added under the current name must not hide the ones curated under
    # the label: the species wears all of them, the current name's plates first.
    _make(tmp_path, "classic", "corvus-monedula", "corvus-monedula-2", "coloeus-monedula")
    for reported in ("Corvus monedula", "Coloeus monedula"):
        assert [p.stem for p in variants_for(reported, tmp_path / "classic")] == [
            "coloeus-monedula",
            "corvus-monedula",
            "corvus-monedula-2",
        ]


def test_variants_reach_back_to_each_older_spelling(tmp_path):
    # The blue crane has two: v2.4's label, and a spelling since corrected.
    _make(tmp_path, "classic", "anthropoides-paradiseus", "grus-paradisea")
    assert [p.stem for p in variants_for("Grus paradiseus", tmp_path / "classic")] == [
        "anthropoides-paradiseus",
        "grus-paradisea",
    ]


def test_drawable_keys_name_a_reclassified_bird_once(tmp_path):
    """One bird, one key - whichever spelling it is filed under. The non-windowed
    modes match against this one listing, and both spellings in it would let a
    station that has heard the bird under each draw it twice."""
    _make(tmp_path, "classic", "corvus-monedula", "turdus-merula")
    assert drawable_keys(tmp_path / "classic") == {"coloeus-monedula", "turdus-merula"}


def test_a_kept_listing_is_read_again_when_the_folder_changes(tmp_path):
    _make(tmp_path, "classic", "turdus-merula")
    birds = tmp_path / "classic" / BIRDS
    os.utime(birds, (0, 1))  # long settled, so the listing is kept
    assert drawable_keys(tmp_path / "classic") is drawable_keys(tmp_path / "classic")

    _make(tmp_path, "classic", "corvus-corax", "corvus-corax-2")
    assert drawable_keys(tmp_path / "classic") == {"turdus-merula", "corvus-corax"}
    assert len(variants_for("Corvus corax", tmp_path / "classic")) == 2

    os.utime(birds, (0, 2))
    assert drawable_keys(tmp_path / "classic") is drawable_keys(tmp_path / "classic")
    (birds / "turdus-merula.png").unlink()
    assert drawable_keys(tmp_path / "classic") == {"corvus-corax"}


def test_image_for_is_none_when_the_active_style_has_nothing(tmp_path):
    _make(tmp_path, "classic", "turdus-merula")
    _make(tmp_path, "custom", "corvus-corax")
    assert image_for("Turdus merula", tmp_path / "classic", 0).stem == "turdus-merula"
    assert image_for("Turdus merula", tmp_path / "custom", 0) is None
    assert image_for("Corvus corax", tmp_path / "classic", 0) is None
    assert image_for("Turdus merula", None, 0) is None


def test_a_bird_wears_one_variant_a_day_and_a_different_one_across_days(tmp_path):
    _make(tmp_path, "classic", "turdus-merula", "turdus-merula-2", "turdus-merula-3")
    # Pinned: hash() is salted per process, and a restart must not change the page.
    week = [image_for("Turdus merula", tmp_path / "classic", d).stem for d in range(739000, 739006)]
    assert week == [
        "turdus-merula",
        "turdus-merula",
        "turdus-merula-2",
        "turdus-merula-2",
        "turdus-merula",
        "turdus-merula",
    ]
    days = range(739000, 739060)
    assert len({image_for("Turdus merula", tmp_path / "classic", d) for d in days}) == 3


def test_two_birds_variants_are_not_paired_for_good(tmp_path):
    # Stepping every bird by the day would hold the offset between two birds with
    # as many variants fixed: three of their nine pairings, forever.
    _make(tmp_path, "classic", "turdus-merula", "turdus-merula-2", "turdus-merula-3")
    _make(tmp_path, "classic", "corvus-corax", "corvus-corax-2", "corvus-corax-3")
    pairs = {
        (
            image_for("Turdus merula", tmp_path / "classic", d).stem,
            image_for("Corvus corax", tmp_path / "classic", d).stem,
        )
        for d in range(739000, 739060)
    }
    assert len(pairs) > 3


def test_perches_come_from_the_active_style(tmp_path):
    _make(tmp_path, "classic", "turdus-merula")
    (tmp_path / "classic" / PERCHES).mkdir()
    (tmp_path / "classic" / PERCHES / "birch-twig.png").write_bytes(b"x")
    _make(tmp_path, "custom", "turdus-merula")
    assert [p.name for p in perches_for(tmp_path / "classic")] == ["birch-twig.png"]
    # A style with none draws none rather than borrowing the other style's hand.
    assert perches_for(tmp_path / "custom") == []
    assert perches_for(None) == []


def test_a_perch_folder_is_not_mistaken_for_a_species(tmp_path):
    _make(tmp_path, "classic")
    (tmp_path / "classic" / PERCHES).mkdir()
    assert variants_for("Perches", tmp_path / "classic") == []


def _manifest(images_dir, style, record):
    (images_dir / style / MANIFEST).write_text(json.dumps(record))


def test_provenance_comes_from_the_styles_manifest(tmp_path):
    _make(tmp_path, "classic", "turdus-merula", "turdus-merula-2")
    _manifest(
        tmp_path,
        "classic",
        {
            "birds/turdus-merula.png": {"source": "Gould", "url": "https://example.org/a"},
            "birds/turdus-merula-2.png": {"source": "von Wright", "url": "https://example.org/b"},
        },
    )
    pngs = variants_for("Turdus merula", tmp_path / "classic")
    assert [source_of(p) for p in pngs] == ["Gould", "von Wright"]
    assert [origin_of(p) for p in pngs] == ["https://example.org/a", "https://example.org/b"]


def test_a_perch_is_keyed_by_its_path_under_the_style(tmp_path):
    # One manifest per style, so a subfolder's files carry their folder in the key.
    _make(tmp_path, "classic", "turdus-merula")
    perches = tmp_path / "classic" / PERCHES
    perches.mkdir()
    (perches / "birch-twig.png").write_bytes(b"")
    _manifest(
        tmp_path,
        "classic",
        {"perches/birch-twig.png": {"source": "von Wright", "url": "https://example.org/p"}},
    )
    perch = perches_for(tmp_path / "classic")[0]
    assert source_of(perch) == "von Wright"
    assert origin_of(perch) == "https://example.org/p"


@pytest.mark.parametrize("entry", [{"source": "Gould"}, {"source": "Gould", "url": None}])
def test_an_entry_may_carry_a_source_and_no_url(tmp_path, entry):
    # Not every plate has a page to cite; the work it came from still holds.
    _make(tmp_path, "classic", "turdus-merula")
    _manifest(tmp_path, "classic", {"birds/turdus-merula.png": entry})
    assert source_of(tmp_path / "classic" / BIRDS / "turdus-merula.png") == "Gould"
    assert origin_of(tmp_path / "classic" / BIRDS / "turdus-merula.png") == ""


@pytest.mark.parametrize(
    ("address", "kept"),
    [
        ("http://example.org", True),
        ("HTTPS://example.org", True),
        ("javascript:alert(1)", False),
        ("//example.org", False),
        ("LICENSE.md", False),
        (None, False),
    ],
)
def test_only_a_web_address_becomes_a_link(tmp_path, address, kept):
    """A pack's files are not ours, and each of these ends up as a link on a page."""
    _make(tmp_path, "photo", "turdus-merula")
    entry = {"source": "Jo", "url": address, "licence": "CC0 1.0", "licence_url": address}
    _manifest(tmp_path, "photo", {"birds/turdus-merula.png": entry})
    (tmp_path / "photo" / STYLE_SPEC).write_text(json.dumps({"url": address}))
    bird = tmp_path / "photo" / BIRDS / "turdus-merula.png"
    link = address if kept else ""
    assert origin_of(bird) == link
    assert licence_of(bird) == ("CC0 1.0", link)
    assert style_spec(tmp_path / "photo").url == link


def test_terms_that_are_not_text_are_none(tmp_path):
    (tmp_path / STYLE_SPEC).write_text('{"paper_halo":false,"terms":["CC0"]}')
    assert style_spec(tmp_path) == StyleSpec(paper_halo=False)


def test_a_style_with_no_manifest_resolves_cleanly(tmp_path):
    # A hand-filled `custom/` ships nothing but images; that is not a failure.
    _make(tmp_path, "custom", "turdus-merula")
    assert source_of(tmp_path / "custom" / BIRDS / "turdus-merula.png") == ""
    assert origin_of(tmp_path / "custom" / BIRDS / "turdus-merula.png") == ""


def test_a_file_the_manifest_omits_has_no_provenance(tmp_path):
    _make(tmp_path, "classic", "turdus-merula", "corvus-corax")
    _manifest(tmp_path, "classic", {"birds/turdus-merula.png": {"source": "Gould"}})
    assert source_of(tmp_path / "classic" / BIRDS / "corvus-corax.png") == ""


def test_an_entry_that_is_not_a_record_is_dropped(tmp_path):
    # The shape changed once already; a leftover string must not crash a render.
    _make(tmp_path, "classic", "turdus-merula", "corvus-corax")
    _manifest(
        tmp_path,
        "classic",
        {
            "birds/turdus-merula.png": "gould/turdus-merula.png",
            "birds/corvus-corax.png": {"source": "Gould"},
        },
    )
    assert source_of(tmp_path / "classic" / BIRDS / "turdus-merula.png") == ""
    assert source_of(tmp_path / "classic" / BIRDS / "corvus-corax.png") == "Gould"


def test_a_rewritten_manifest_is_read_again(tmp_path):
    # Cached per folder, so an edit under the running frame has to invalidate it.
    _make(tmp_path, "classic", "turdus-merula")
    path = tmp_path / "classic" / BIRDS / "turdus-merula.png"
    _manifest(tmp_path, "classic", {"birds/turdus-merula.png": {"source": "Gould"}})
    assert source_of(path) == "Gould"
    _manifest(tmp_path, "classic", {"birds/turdus-merula.png": {"source": "von Wright"}})
    manifest_path = tmp_path / "classic" / MANIFEST
    os.utime(manifest_path, (0, manifest_path.stat().st_mtime + 1))
    assert source_of(path) == "von Wright"


def test_a_broken_manifest_is_not_fatal(tmp_path):
    _make(tmp_path, "classic", "turdus-merula")
    (tmp_path / "classic" / MANIFEST).write_text("{ not json")
    assert source_of(tmp_path / "classic" / BIRDS / "turdus-merula.png") == ""


def test_only_a_literal_false_turns_the_halo_off(tmp_path):
    assert style_spec(tmp_path).paper_halo
    kept = (
        "{",
        "[]",
        "{}",
        '{"paper_halo":0}',
        '{"paper_halo":"false"}',
        '{"paper_halo":null}',
        '{"rendering":{"paper_halo":false}}',
    )
    for i, text in enumerate(kept):
        folder = tmp_path / str(i)
        folder.mkdir()
        (folder / STYLE_SPEC).write_text(text)
        assert style_spec(folder).paper_halo
    (tmp_path / STYLE_SPEC).write_text('{"paper_halo":false}')
    assert not style_spec(tmp_path).paper_halo


def test_a_style_spec_key_this_release_does_not_know_is_ignored(tmp_path):
    (tmp_path / STYLE_SPEC).write_text('{"paper_halo":false,"not yet":1}')
    assert not style_spec(tmp_path).paper_halo


def test_a_half_written_style_spec_is_read_again(tmp_path):
    # Not cached while it cannot be read, or a poll that lands mid-save would stick.
    spec = tmp_path / STYLE_SPEC
    spec.write_text("")
    stamp = spec.stat().st_mtime
    assert style_spec(tmp_path).paper_halo
    spec.write_text('{"paper_halo":false}')
    os.utime(spec, (stamp, stamp))
    assert not style_spec(tmp_path).paper_halo


@pytest.mark.parametrize(
    ("text", "wanted"),
    [("-8", -8), ("60", 60)] + [(text, 0) for text in ("true", "-9", "61", "1.5", '"14"', "null")],
)
def test_only_a_whole_number_in_range_counts_as_spacing(tmp_path, text, wanted):
    assert style_spec(tmp_path).spacing == 0
    (tmp_path / STYLE_SPEC).write_text('{"paper_halo":false,"spacing":' + text + "}")
    # The rest of the file still counts.
    assert style_spec(tmp_path) == StyleSpec(paper_halo=False, spacing=wanted)


def test_perches_filter_by_region_with_fallback(tmp_path):
    _make(tmp_path, "classic", "turdus-merula")
    perches = tmp_path / "classic" / PERCHES
    perches.mkdir()
    (perches / "birch.png").write_bytes(b"x")
    (perches / "banksia.png").write_bytes(b"x")
    _manifest(
        tmp_path,
        "classic",
        {
            "perches/birch.png": {"source": "michaux", "region": "europe"},
            "perches/banksia.png": {"source": "curtis", "region": "oceania"},
        },
    )
    assert [p.name for p in perches_for(tmp_path / "classic", ["oceania"])] == ["banksia.png"]
    both = perches_for(tmp_path / "classic", ["europe", "oceania"])
    assert both == perches_for(tmp_path / "classic")
    # Regions with no perch here draw them all rather than nothing.
    assert perches_for(tmp_path / "classic", ["africa"]) == perches_for(tmp_path / "classic")
    assert perch_regions(tmp_path / "classic") == [
        ("europe", "Europe", 1),
        ("oceania", "Oceania", 1),
    ]
