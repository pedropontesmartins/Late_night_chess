
# ♟️ Late Night Chess

A little chess, a little coffee, and a lot of late nights.

**[Play Late Night Chess in your browser](https://pedropontesmartins.github.io/Late_night_chess/)**

Late Night Chess is all about capturing the feeling of playing chess in a cozy café at 2 AM. Warm coffee, dim lights, quiet music, rainy windows, and a board waiting for its next move.

Inspired by café culture, retro technology, old computers, and the peaceful atmosphere of late-night work sessions.

No rush. No pressure. Just enjoy the game.

** Grab a coffee. Make your move. And stay a little longer.**

The browser version is a two-player game on one device. The original Pygame application remains available to run locally; GitHub Pages serves the browser version from the repository root.

## Run the desktop version

Install Python and the packages in `requirements.txt`, then run `python main.py`.

## Local online mode

Online mode relays a game between two desktop clients on the same computer. It binds only to `127.0.0.1` and cannot be reached by other devices on your network or over the internet.

1. In one terminal, start the relay with `python main.py --server`.
2. In two other terminals, start a client with `python main.py --mode online` in each, or choose **ONLINE MATCH** from the menu.

The clients wait until both players are connected before either can move. Do not change the server bind address to a public or network interface.


