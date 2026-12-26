# How it feels beside heavy work, measured

`python measure_feel.py` on an empty Windows PC of GitHub with 4 threads, 2026-12-26 (run 52026618614, commit d1070db). Every run of `clean-pc.yml` measures again.
A made-up window draws 60 pictures a second. Beside it one busy program runs for each thread.

| Beside the window | Late pictures | Slowest 99 of 100 | Work done |
|---|---|---|---|
| nothing | 0.3% | 0 ms | 0 |
| 60% of the threads, last in line (the ceiling until 3.2) | 0.0% | 2.1 ms | 10,443 |
| **all but one thread, last in line (since 3.3)** | 0.0% | 0.2 ms | **16,782** |
| all but one thread, middle place (a helper) | 0.6% | 5.4 ms | 17,035 |
| all threads, last in line | 0.0% | 0.2 ms | 19,444 |
| all threads, same place as the window | 33.1% | 1669 ms | 20,485 |

So the place in line keeps the window smooth, not the ceiling. Without a game the ceiling is gone. One thread stays free for Windows.

| Two heavy jobs of the same size | First done after | Second done after |
|---|---|---|
| side by side | 1.3 s | 1.3 to 1.4 s |
| **one after the other (the queue)** | **0.7 s** | 1.3 s |

So the queue brings the first result in half the time, and the last one no later.

Not measured: a real game, a graphics card, PCs with other processors. While a game runs the ceilings stay for that reason.
