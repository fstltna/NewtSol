# NewtSol

Version 1.4. See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

Solitaire for the MessagePad 2000/2100 (Newton OS 2.1), with room for more games. Klondike, FreeCell, Golf and TriPeaks are built in. Others can be added by installing game packages. Aces Up, Pyramid, Scorpion, Spider and Yukon are included. FreeCell can also be played as Baker's Game, and Yukon as Russian Solitaire: choose them under **New**.

![From the test simulator](screenshots.png)

## Installing

Install `NewtSol.pkg` in Einstein or on the 2100. It appears in Extras as **NewtSol**. For the others, also install their packages from `games/`, before or after. Use the NewtSol of the same release: an older one leaves out games that are too new for it. A game package has no icon of its own to open; its game appears under **Games**.

## Playing

Drag a card to where it should go. Or tap it, then tap where it should go. Tapping it twice sends it to the best place. In Golf and TriPeaks one tap plays a card.

| Button | What it does |
|---|---|
| Games | Choose a game, see how you did. Each keeps its place until you come back |
| New | A new deal, with the game's options, or the same deal again |
| Undo | Takes back moves, right to the start |
| Hint | Shows a move |
| Collect | Sends home every card that can go |
| Rules | How to play the game on the table |
| i | About, and how to use NewtSol |

A deal counts as played when you win it, or when you start another after moving a card.

## Adding games

See [PLUGINS.md](PLUGINS.md).

## Files

| File | What it is |
|---|---|
| `NewtSol.pkg` | The ready-to-install package |
| `NewtSol.f`, `.ns` | The whole program as one text file, with Mac (CR) line endings for NTK and with Unix ones |
| `src/` | The parts it is joined from: `views`, `cards` (pictures), `games` (the rules), `engine` |
| `plugins/` | Sources of the game packages, and `register.ns`, which is the same for all |
| `games/` | The game packages, ready to install, and their joined sources |
| `icon/` | Extras icon |
| `pkg/`, `tests/`, `tools/` | Scripts to build, test, and draw the cards and icon |

After changing anything in `src/` or `plugins/`, run `python3 pkg/join.py`.

## Building with NTK 1.6.4

The application:

1. **File > New Project**, then **Project > Settings**: Application Name `NewtSol`, Application Symbol `NewtSol:fstltna`, Platform `Newton 2.1`.
2. Add `NewtSol.f`.
3. **File > New Layout**, draw one plain **clView**, save it as `NewtSol.lyt`, add it and mark it as the main layout. Keep `NewtSol.f` above it.
4. Give the clView an **afterScript** slot:

   ```
   foreach slot, val in kSlBase do thisView.(slot) := val;
   ```

5. For the icon, copy `icon/NewtSol Icons` with its `.rsrc` and `.finf` entries into the BasiliskII shared folder and add it to the project.
6. **Project > Build Package**.

A game package is a project of its own: choose **Auto Part** as the kind of output, name the package `NewtSolYukon:fstltna`, and add only `games/NewtSolYukon.f`. The others are made the same way.

## Building without NTK

Build [tntk](https://github.com/ekoeppen/tntk) with `pkg/newt0-fixes.patch` applied, exactly as in NewtonGammon's README, then:

    python3 pkg/build.py ../tntk/build/tntk ../tntk/examples/native

This builds the application and everything in `plugins/`.

## What's been tested

`python3 tests/test_game.py` (Python 3 with Pillow) runs in a simulated Newton; with `-p` it runs the compiled packages. A robot plays every game by dragging and tapping, checking after moves that no card is lost, that the picture is right, and that Undo leads back to the first deal. It also adds and removes a game package while the program is open.

In Einstein, installing and opening NewtSol works, and so does installing Yukon, removing it while it's on the table (Klondike takes its place) and putting it back (the game goes on where it was). Spider has been played there from start to finish, and Pyramid works too. Version 1.3 has also been run in newton-re and in PDA Notes.

**Not tested yet:** Aces Up, Scorpion, Baker's Game and Russian Solitaire outside the simulator, a real Newton (including how fast it is there), and building in NTK.

## License

GPL v3, see `LICENSE`. (C) 2026 Marisa Giancarla
