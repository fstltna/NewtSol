# Writing a game for NewtSol

A game is one frame that says where the piles are and what the rules are. The program does the rest: shuffling, drawing, taps and drags, hints, Undo, saving and statistics.

1. Copy `plugins/Yukon.ns` to `plugins/YourGame.ns` and change it.
2. Run `python3 pkg/build.py ...` as in the README. This makes `games/NewtSolYourGame.pkg`, and `games/NewtSolYourGame.f` for NTK.
3. Install it. The game appears under **Games**.

The four built-in games in `src/games.ns` are made exactly the same way, so they are examples too. `plugins/Spider.ns` is a bigger one, with rules of its own, and `plugins/Pyramid.ns` removes cards in pairs: `CanDrop` allows one card on its partner, and `Moved` then takes both away.

## The frame

| Slot | Meaning |
|---|---|
| `id` | A symbol no other game uses, such as `'yukon`. Saved games go by it |
| `api` | `1`, or the highest number in brackets below that it uses. NewtSol 1.1 knows (2), 1.2 knows (3) and 1.4 knows (4); older ones leave the game out |
| `name`, `version` | Texts |
| `help` | The rules, shown by the **Rules** button. Put an empty line (`\n\n`) between paragraphs; long rules are split into pages there, so keep a paragraph under about 10 lines |
| `cols` | How many cards fit side by side; sets the size of the cards |
| `options` | Optional: up to a few texts, shown under **New**. The rules find the number of the chosen one, from 0, in `opt` |
| `best` | Optional: `'high` or `'low`, whether a high or low result is better |
| `decks` | Optional: how many decks, up to 2 |
| `overlap` | Optional: dots by which cards beside each other overlap |
| `Piles` | A function giving the list of piles |

## Piles

Piles are numbered from 0 in the order of the list, and dealt in that order. Later ones are drawn over earlier ones. Make at most 64.

| Slot | Meaning |
|---|---|
| `kind` | `'column`, `'foundation`, `'cell`, `'stock`, `'waste`, `'peak` or `'discard` (cards out of the game; (4) if they come from a `'column`) |
| `x` | Place, in half cards: 0, 2, 4 are side by side |
| `y` | Place, in quarter cards: 4 is one card lower |
| `fan` | `'down` shows all cards, `'right` the last three; without it only the top one shows |
| `deal` | Cards at the start: a number, or `'rest` for all that are left |
| `up` | How many of those are face up; all if left out |
| `pick` | What can be picked up: `'top`, `'run` (cards that follow each other as in `build`), `'faceUp` (any face-up card with all on top of it); nothing if left out |
| `build` | What goes on the top card: see below; nothing if left out |
| `run` | (2) For `pick: 'run`, when cards must follow each other differently from `build`: Spider has `build: 'down, run: 'suit` |
| `empty` | What goes on an empty pile: `'any`, or a rank (1 ace, 13 king); nothing if left out |
| `max` | The most cards it holds |
| `tap` | `true`: one tap plays the card |
| `covers` | A list of piles lying on this one. Its card can't be played until they are empty |

`build` is one of:

| | |
|---|---|
| `'alt` | One lower, the other color |
| `'suit` | One lower, the same suit |
| `'down` | One lower, any suit |
| `'up` | One higher, the same suit (foundations) |
| `'thirteen` | (3) The two ranks add up to 13 |
| `'near` | One higher or lower |
| `'nearWrap` | The same, and king and ace join |

A fanned column uses the whole space below it, so don't put another pile there. Face-down cards turn over by themselves when they come free.

## Rules of your own

Many games need no more than that. For others, add any of these functions to the frame; what you leave out works as described.

| Function | Normally |
|---|---|
| `Cards()` | (2) `decks` full decks. A list of the cards to play with; `table` has no piles yet |
| `CanPick(p, i)` | Follows `pick`. May card `i` of pile `p` be picked up, with all on top of it? |
| `CanDrop(from, i, dest)` | Follows `build`, `empty` and `max` |
| `Allowed(from, i, dest)` | (3) Don't replace this one: call it as `:Allowed(...)` in your own `CanDrop` for the normal answer |
| `TapPlays(p, i)` | (3) Follows `tap` |
| `Tell(from, i, dest)` | (3) `nil`. Words for a hint, such as "Pair the 5 of spades with the 8 of hearts." |
| `MaxRun(from, dest)` | 999. The most cards to move at once |
| `StockCount()` | 1. Cards turned over by a tap on the stock |
| `CanRecycle()` | `nil`. `true` lets you go through the stock again |
| `CanDeal()`, `StockTap()` | Whether tapping the stock does anything, and doing it. Replace both if the stock is dealt onto the columns, say |
| `NoDeal()` | (2) What to say when the stock can't be tapped |
| `Worth(from, i, dest, worth)` | (2) `worth`. How good a move is as a hint: over 10 is better than dealing, 80 is very good |
| `Won()` | All cards on the foundations; without foundations, all columns and peaks empty |
| `Moved(from, dest, n)`, `Flipped(p)`, `Dealt()`, `Recycled()` | Nothing. Called afterwards, for keeping score |
| `Result()`, `ScoreText()` | The score. What to keep as best result, and what to show at the top |

(`to` is a word of NewtonScript itself, so it can't be the name of anything.)

## What the program offers

Call these on `table`:

| | |
|---|---|
| `table:Count()`, `table:Pile(p)`, `table:Find('stock)` | Number of piles; the frame of one; the first of a kind |
| `table:Size(p)`, `table:Card(p, i)`, `table:IsUp(p, i)` | Cards in a pile; one of them, 0 at the bottom; is it face up? |
| `table:CardName(c)` | "queen of hearts" |
| `table:Rank(c)`, `table:Suit(c)`, `table:IsRed(c)` | 1 to 13; 0 clubs, 1 diamonds, 2 spades, 3 hearts |
| `table:Fits(c, t, build)`, `table:FitsEmpty(c, what)`, `table:IsRun(p, i)`, `table:Covered(p)` | The checks used by the normal rules |
| `table:Score()`, `table:Moves()`, `table:DeckSize()` | |
| `table:Move(from, dest, n, turn)` | Moves the top `n` cards. `turn` is `true` to turn them over |
| `table:Flip(p)` | Turns over the top card |
| `table:AddScore(d)` | The score never goes below 0 |
| `table:Number(k)`, `table:SetNumber(k, v)` | Eight whole numbers, 0 to 7, for the game's own use |

Change things only through these, never directly, and keep nothing in variables of your own. Then Undo and saving work without any effort. If a game changes its list of piles in a later version, a game saved with the old number of piles is replaced by a new deal.
