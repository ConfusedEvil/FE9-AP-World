"""Archipelago integration for Fire Emblem: Path of Radiance (USA)."""

from worlds.LauncherComponents import Component, SuffixIdentifier, Type, components, launch

from .world import FireEmblemPathOfRadianceWorld

__all__ = ["FireEmblemPathOfRadianceWorld"]


def run_client(*args: str) -> None:
    from .client import main

    launch(main, name="FE9Client", args=args)


components.append(Component(
    "Fire Emblem: Path of Radiance Client",
    func=run_client,
    component_type=Type.CLIENT,
    file_identifier=SuffixIdentifier(".apfe9"),
    game_name="Fire Emblem: Path of Radiance",
    supports_uri=True,
))
