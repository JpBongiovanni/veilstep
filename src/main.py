"""Entry point. From the repo root: python -m src.main"""

from __future__ import annotations

import logging
import sys

import pygame


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    logging.basicConfig(level=logging.INFO, format="veilstep: %(message)s")
    if "--selfcheck" in args:
        from .selfcheck import run

        run()
        return
    pygame.init()
    try:
        pygame.mixer.init()
    except pygame.error:
        logging.warning("audio device unavailable; continuing silent")
    from .game.game import Game

    Game().run()


if __name__ == "__main__":
    main()
