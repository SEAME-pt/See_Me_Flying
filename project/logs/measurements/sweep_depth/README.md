# The sweep depth CSV: a study guide

What every column of `depth_check`'s CSV means, how the columns relate, and how to
read them. All examples are real rows from the flight
`circuit_room_world_20261207-185245` (circuit_flight in room_world, camera at 7 cm;
flown before the camera moved to 13 cm).

How the data is gathered (the command, the scripts and nodes, the pairing):
[HOW_IT_IS_MEASURED.md](HOW_IT_IS_MEASURED.md).

---

## 1. The idea in one paragraph

Every time the drone's camera takes a picture, two things answer the same question
for every pixel: **how far away is what this pixel sees?**

- **The plane sweep** (`sweep_view`, our code) *estimates* it, from the picture and how
  the drone moved since the previous one. Where it can't tell, it says `NaN`
  ("no answer").
- **Gazebo** *knows* it exactly: a depth camera (`fpv_depth`) sits at the same place as
  the camera, looking the same way. This is the answer key.

`depth_check` puts the two side by side, pixel by pixel, and writes **one row per
picture** with the score. Gazebo is the teacher, the sweep is the student, the CSV is
the marked test.

```
 camera picture ──► sweep_view ──► sweep depth map   (320 x 240, metres or NaN)
                                          │
                                          ├──► depth_check ──► one CSV row
                                          │
 Gazebo depth camera ──────────► true depth map    (640 x 480 → averaged 2x2 → 320 x 240)
```

One picture = 320 × 240 = **76,800 pixels**. Every column of a row summarises those
76,800 comparisons.

---

## 2. The two files

| File | Rows | What it is |
|---|---|---|
| `…185245.csv` | 127, one per picture | The flight frame by frame: *when* was the sweep good or bad |
| `…185245_summary.csv` | 1 | The whole flight at once: **the numbers to report** |

They have the same columns, except that the summary has no `t`. Section 7 explains
how the summary is built; it is **not** the average of the rows.

---

## 3. The foundation: four kinds of pixel

Every column is built from one sorting of the pixels. For each pixel, ask two
questions:

1. **Did the sweep give a distance?** (yes, or `NaN`)
2. **Is something really there?** (does Gazebo have a true distance for it?)

|  | **Something really there** | **Nothing there** (nothing within 50 m) |
|---|---|---|
| **Sweep gave a distance** | **A: compared.** Real answer, error can be measured | **B: false alarm.** The sweep made something up |
| **Sweep said NaN** | **C: missed.** Something there, the sweep didn't see it | **D: quiet.** Nothing there, nothing said: correct |

Frame **t = 80.9** sorted this way:

| Box | Pixels | % of image | Column that counts it |
|---|---|---|---|
| A: compared | 13,879 | 18.1% | `compared_px` |
| B: false alarm | 1,503 | 2.0% | `no_truth_px` |
| C: missed | ≈ 7,600 | ≈ 9.9% | (not stored; see `coverage`) |
| D: quiet | ≈ 53,800 | ≈ 70% | (not stored) |

All the other columns follow from these boxes:

- `answered` = **A + B**, as a share of the image
- `coverage` = **A ÷ (A + C)**, roughly (exact rule in section 4)
- the error columns (`rmse_m`, `mae_m`, `bias_m`, `rel_median`, the bands) look
  **only at box A**, because only there are both a guess and a truth to subtract

> Why is "nothing there" so common? room_world has **no walls**: the room is a floor
> and furniture, and the camera looks 20° up. Above the furniture, Gazebo sees
> nothing within 50 m.

---

## 4. Every column

Each entry gives what the column is, how it is computed, a real example, and how to
read it.

### `t`: when
- **What:** the time the picture was taken, in **seconds of simulated time since
  Gazebo started** (not since takeoff, not wall-clock).
- **Example:** `t = 80.9`, about 81 s into the sim, on the last side of the route.
- **Read it:** it says *when* something happened. Rows are not evenly spaced: the
  camera takes 10 pictures/s, but a row is only written when the sweep finished one
  and its Gazebo partner (within 0.01 s) was found, so about 1.6 rows/s.

### `frames`: how many pictures
- **What:** always `1` in a row. In the summary: how many pictures were added together.
- **Example:** summary `frames = 127`: 44 with a sweep, 83 without.

### `answered`: how much of the image got a distance
- **What:** pixels the sweep gave a distance ÷ all pixels.
  ```
  answered = (A + B) / 76,800
  ```
- **Example (t = 80.9):** `0.2003` → (13,879 + 1,503) / 76,800 = 15,382 / 76,800.
- **Read it:** how much of the picture the sweep *filled in*. **Higher is not better.**
  It counts false alarms too: at t = 40.3, `answered = 0.91`, but 92% of those answers
  are about empty space (see section 6).

### `coverage`: how much of what's really there it found
- **What:** of the pixels where something really is within the sweep's range
  (Gazebo's distance between `nearest` = 0.35 m and `farthest` = 8 m), the share the
  sweep answered.
  ```
  coverage = pixels answered with something there (0.35–8 m)
             ─────────────────────────────────────────────────
             pixels with something there (0.35–8 m)
  ```
- **Example (t = 80.9):** `0.647`. About 21,400 pixels (about 28% of the image) had
  something between 0.35 and 8 m. The sweep answered 65% of them and missed the other
  35%.
- **Read it:** "of the things it should see, how many did it see?" False alarms (B)
  are **not** in it. Two traps:
  - It doesn't say whether the answers are *right*. A pixel counts as covered even if
    the distance is wrong. Accuracy is the error columns.
  - It is not a share of `answered`. The two have different totals (see section 5).
  - It is a little unfair at the far end. It counts things up to 8 m, but the sweep
    can only answer up to **5.13 m** (the last of its 40 guesses is thrown away; see
    section 8), so things at 5–8 m always count as missed.

### `compared_px`: box A
- **What:** pixels with **both** a sweep distance and a true distance. Every error
  column is computed over exactly these pixels.
- **Example (t = 80.9):** `13,879`.
- **Read it:** how much evidence the error numbers in this row rest on. Thousands is
  solid; a few dozen is noise.

### `no_truth_px`: box B, false alarms
- **What:** pixels where the sweep gave a distance but Gazebo has **no** true distance
  (nothing within 50 m; or a 2×2 block where part of it sees nothing).
- **Example (t = 80.9):** `1,503`. At t = 40.3: `64,350`.
- **Read it:** every one of these is wrong, since the sweep said "there's something at
  X m" about empty space. They are **not in the RMSE** (there's nothing to subtract
  from), so always read this next to `rmse_m`.

### `rmse_m`: the main error number
- **What:** root mean square error, in metres, over box A.
  ```
  error  = sweep distance − true distance        (per pixel)
  rmse_m = √( average of error² )
  ```
- **Example (t = 80.9):** `0.567 m`.
- **Read it:** the "typical" error, with **big mistakes weighted heavily**, because of
  the square. One pixel off by 3 m adds as much as 900 pixels off by 10 cm. This is
  the number the issue asks for.

### `mae_m`: average size of the error
- **What:** mean of |error| over box A.
- **Example (t = 80.9):** `0.354 m`.
- **Read it:** the plain average miss. Always ≤ `rmse_m`. The **gap** between them
  tells how uneven the errors are. Here RMSE is 1.6 × MAE: most pixels are close, a
  few are far off.

### `bias_m`: which way it's wrong
- **What:** mean of error **with its sign** over box A.
- **Example (t = 80.9):** `−0.139 m`.
- **Read it:**
  - **negative:** the sweep says things are **closer** than they are (the cautious
    side, good for collision avoidance)
  - **positive:** it says **farther** (the dangerous side)
  - near 0: errors cancel out. That doesn't mean small errors; check MAE.

  In this flight 40 of the 44 frames with a sweep are negative. The 4 positive ones
  are t = 21.4, 55.9, 62.1, 63.2.

### `rel_median`: error in percent of the distance
- **What:** the **median** of |error| ÷ true distance over box A. Half the pixels are
  better than this, half worse.
- **Example (t = 80.9):** `0.0885`: half the pixels are within about 8.8% of their true
  distance.
- **Read it:** fair across distances. 10 cm at 1 m and 50 cm at 5 m are both 10%.
  Being a median, a few wild pixels don't move it. Stored in steps of 0.1%, reported
  as the middle of the step (0.0885 = between 8.8% and 8.9%).

### Bands: `rmse_near_m`, `near_px`, `rmse_mid_m`, `mid_px`, `rmse_far_m`, `far_px`
- **What:** box A split by the **true** distance, with the RMSE of each part:

  | Band | True distance | t = 80.9: RMSE | t = 80.9: pixels |
  |---|---|---|---|
  | near | < 1.5 m | 0.121 m | 2,537 |
  | mid | 1.5 – 4 m | 0.615 m | 10,923 |
  | far | > 4 m | 0.823 m | 419 |

- **Read it:** where the error comes from. **Near is what matters for not crashing.**
  Always check the `_px` count before trusting a band's RMSE. At t = 8.0,
  `rmse_near_m = 3.21 m` sounds terrible, but it's 18 pixels: meaningless. A band with
  0 pixels has RMSE `nan`.

---

## 5. How the columns relate

These hold **exactly** in every row of this file (checked):

```
answered × 76,800  =  compared_px + no_truth_px                (A + B)
compared_px        =  near_px + mid_px + far_px                (the bands split A)
rmse_m²            =  (near_px·rmse_near² + mid_px·rmse_mid² + far_px·rmse_far²) / compared_px
```

Check them with t = 80.9:

```
0.20029 × 76,800              = 15,382  = 13,879 + 1,503                      ✓
2,537 + 10,923 + 419          = 13,879                                       ✓
(2537·0.1207² + 10923·0.6154² + 419·0.8228²) / 13879 = 0.3212 → √ = 0.567  = rmse_m ✓
```

These are always true:

```
|bias_m|  ≤  mae_m  ≤  rmse_m          (t = 80.9:  0.139 ≤ 0.354 ≤ 0.567)
coverage ≈ compared_px / pixels-with-something-in-0.35–8-m
```

### `answered` vs `coverage`: the same pixels, two different totals

Both are built on box A, divided by a different total. For t = 80.9:

```
answered = 20%  =   A 18%  +  B 2% (false alarms)
coverage = 65%  =   A 18%  ÷  (A 18% + C 10% missed)  =  18 / 28
```

| Question | Total it's measured against | t = 80.9 |
|---|---|---|
| How much of the image got a distance? (`answered`) | the whole image | 20% |
| Of the sweep's answers, how many point at something real? (not a column: A ÷ (A+B)) | the sweep's answers (20%) | ≈ 90% |
| Of the real things, how many did it answer? (`coverage`) | what's really there (28%) | 65% |

### Rows with no sweep

When the drone takes off, turns or hovers, the sweep doesn't run (it needs the camera
to move forward or sideways between pictures). The row then has `answered = 0`,
`coverage = 0`, `compared_px = 0`, and every error column is `nan`. 83 of the 127 rows
are like this. They are not errors; they mean "nothing to mark".

---

## 6. Five real frames, read in full

### t = 2.0: no sweep
```
answered 0  coverage 0  compared_px 0  no_truth_px 0  rmse nan …
```
The drone is taking off. No sweep ran, so there's nothing to compare. The row only
shows that a picture existed.

### t = 8.0: the first sweep, and a small-sample trap
```
answered 0.102  coverage 0.343  compared_px 7,142  no_truth_px 725
rmse 1.149  mae 0.786  bias −0.606  rel_median 0.1405
near 3.212 m (18 px)   mid 0.723 m (4,880 px)   far 1.727 m (2,244 px)
```
- The first frame of side 1. It answered 10% of the image and found 34% of what was
  there.
- `bias −0.61`: strongly "too close". The first sweeps of a straight stretch have the
  least movement to work with.
- **Trap:** `rmse_near = 3.21 m` is from **18 pixels**. Ignore it.
- The far band (2,244 px, RMSE 1.73 m) pulls the overall RMSE up.

### t = 21.4: a bad frame that says "farther"
```
answered 0.047  coverage 0.128  compared_px 2,538  no_truth_px 1,042
rmse 1.121  mae 0.805  bias +0.104  rel_median 0.1535
near 1.634 m (334 px)   mid 1.013 m (1,377 px)   far 1.035 m (827 px)
```
- The end of side 1, just before the turn. Coverage falls to 13%.
- **Bias is positive**: one of only 4 frames where the sweep says things are
  *farther* than they are, the dangerous direction.
- `near` RMSE is 1.63 m over 334 pixels. That's a real sample, and the worst kind of
  error: something close, read wrong.
- 1,042 false alarms against 2,538 compared: 29% of its answers are made up.

### t = 40.3: looks like the best frame, isn't
```
answered 0.911  coverage 0.615  compared_px 5,596  no_truth_px 64,350
rmse 0.180  mae 0.123  bias −0.028  rel_median 0.0475
near 0.141 m (231 px)   mid 0.182 m (5,365 px)   far nan (0 px)
```
- Side 2. RMSE 0.18 m and 4.8% median error, the best of the flight on paper.
- But **91% of the image got a distance, and 64,350 of those 69,946 answers (92%)
  are about empty space.** Only about 12% of this picture has anything in it. The
  sweep most likely filled the plain grey background with a distance (the
  blank-surface fill gives a distance to plain areas).
- The RMSE is low because the false alarms **can't** enter it.
- **Lesson: never read `rmse_m` without `no_truth_px` and `answered` next to it.**
  The 5 frames of side 2 (t = 38.4 to 40.3) hold **79% of all false alarms of the
  flight** (240,665 of 304,543).

### t = 80.9: a good, honest frame
```
answered 0.200  coverage 0.647  compared_px 13,879  no_truth_px 1,503
rmse 0.567  mae 0.354  bias −0.139  rel_median 0.0885
near 0.121 m (2,537 px)   mid 0.615 m (10,923 px)   far 0.823 m (419 px)
```
- Side 4, near the end. A lot of evidence (13,879 px), few false alarms (10% of its
  answers).
- Near things (2,537 px) are read to **12 cm**: what collision avoidance needs.
- Errors grow with distance: 0.12 → 0.62 → 0.82 m.
- Leans "too close" by 14 cm on average: the cautious side.

---

## 7. The summary file

```
frames 127  answered 0.0735  coverage 0.149  compared_px 412,260  no_truth_px 304,543
rmse 0.805  mae 0.504  bias −0.196  rel_median 0.1145
near 0.457 m (79,875 px)   mid 0.698 m (257,585 px)   far 1.293 m (74,800 px)
```

### How it's built

The summary is **not the average of the rows**. It pours every compared pixel of
every frame into one pot and computes each metric once over the pot. Frames with more
pixels weigh more; frames with no sweep add nothing to the errors.

| Column | How it relates to the rows (checked) |
|---|---|
| `frames` | number of rows (127) |
| `compared_px`, `no_truth_px`, `near/mid/far_px` | **sum** of the column |
| `answered` | mean of the column (every frame has the same pixel count) |
| `rmse_m` | √( Σ rmse² × compared_px / Σ compared_px ) = 0.805. The plain mean of the rows' RMSE is 0.793, which is the wrong way to combine them |
| `mae_m`, `bias_m` | mean of the rows weighted by `compared_px` |
| `coverage` | over all pixels with something there; **can't** be rebuilt from the rows (the row doesn't store that count). The mean of the rows is 0.154; the summary is 0.149 |
| `rel_median` | the median over *every* pixel's relative error; **can't** be rebuilt from the rows' medians |

### What it says

- **RMSE 0.81 m, MAE 0.50 m.** A typical answer is off by half a metre, with some big
  misses.
- **Bias −0.20 m.** It leans toward "closer than real".
- **Half the answers within 11.5%** of the true distance.
- **Near 0.46 m / mid 0.70 m / far 1.29 m.** Error grows with distance.
- **Coverage 15% over the flight**, but that counts the 83 frames with no sweep as 0.
  On frames with a sweep only, it averages about 44%.
- **304,543 false alarms vs 412,260 compared**: 42% of all the sweep's answers were
  about empty space, mostly from the 5 frames of side 2.

---

## 8. Why the far errors are big: the 40 guesses

The sweep doesn't measure distance directly. It tries **40 fixed distances**
(`nearest` 0.35, `farthest` 8.0, `steps` 40 in `sweep.yaml`), spread evenly in
1/distance, and keeps the one that fits best:

```
0.35 0.36 0.37 0.38 0.39 0.40 0.41 0.42 0.44 0.45 0.46 0.48 0.50 0.51
0.53 0.55 0.58 0.60 0.63 0.66 0.69 0.72 0.76 0.80 0.85 0.90 0.97 1.04
1.12 1.21 1.32 1.46 1.62 1.83 2.10 2.47 2.98 3.77 5.13 8.00
```

- The first and last are thrown away (a best fit at the end usually means "beyond the
  end"), so real answers are **0.36 to 5.13 m**.
- They're 1 cm apart up close and **1.4 m apart between 3.77 and 5.13**. A thing at
  4.4 m can only be called 3.77 or 5.13. That alone is about 0.6 m of error, and it
  explains much of `rmse_far` and the negative bias (things at 6–7 m are called 5.13).
- Plain areas filled by the blank-surface step can land between the guesses.

---

## 9. The flight as a timeline

The rows' times line up with circuit_flight's route (5 m, turn, 3 m, turn, 5 m, turn,
3 m):

| t (s) | What the drone does | Rows | Sweep | RMSE (m) | Coverage | Notes |
|---|---|---|---|---|---|---|
| 0.7 – 7.5 | takeoff | 18 | no | none | none | |
| 8.0 – 22.0 | **side 1**, 5 m | 20 | yes | 0.60 – 1.15 | 12 – 58% | coverage climbs, then drops at the end |
| 23.8 – 37.5 | turn | 32 | no | none | none | |
| 38.4 – 40.3 | **side 2**, 3 m | 5 | yes | 0.18 – 0.44 | 50 – 61% | ⚠ 79% of all false alarms |
| 41.5 – 44.6 | turn | 7 | no | none | none | |
| 45.4 – 63.2 | **side 3**, 5 m | 13 (+ 5 empty) | yes | 0.75 – 1.16 | 30 – 59% | 3 of the 4 "farther" frames |
| 64.8 – 78.0 | turn | 21 | no | none | none | |
| 78.2 – 80.9 | **side 4**, 3 m | 6 | yes | 0.51 – 0.66 | 53 – 65% | the cleanest stretch |

---

## 10. What the CSV does *not* tell you

- **Whether a covered pixel is right.** That's the error columns.
- **How many pixels had something there.** Not stored. It can only be estimated from
  `compared_px / coverage` (see section 5).
- **The share of answers that are real** (A ÷ (A+B)). Not a column; compute it as
  `compared_px / (compared_px + no_truth_px)`.
- **Edges of objects.** The true map is averaged 2×2 to match the sweep's size. A
  block across an edge gets an in-between distance, which adds a little error at
  edges.
- **The real drone.** Gazebo's picture is clean (no noise, perfect lens, exact
  odometry). Expect the real camera to do worse.

---

## 11. Quick reference

| Column | One line | Good is | Watch out |
|---|---|---|---|
| `t` | sim time of the picture, s | none | not since takeoff |
| `frames` | pictures in this row / summary | none | includes frames with no sweep |
| `answered` | share of the image that got a distance | — | includes false alarms |
| `coverage` | share of real things (0.35–8 m) that got a distance | high | not accuracy; unfair past 5.13 m |
| `compared_px` | pixels with guess and truth | many | the error columns' sample size |
| `no_truth_px` | distances given to empty space | low | not in the RMSE |
| `rmse_m` | typical error, big misses weighted | low | read with `no_truth_px` |
| `mae_m` | average error size | low | gap to RMSE = uneven errors |
| `bias_m` | average signed error | near 0 or slightly negative | positive = says "farther" (dangerous) |
| `rel_median` | median error as % of distance | low | robust to wild pixels |
| `rmse_<band>_m` | RMSE for true < 1.5 / 1.5–4 / > 4 m | low, **near** most | check `<band>_px` first |
| `<band>_px` | pixels in the band | many | < a few hundred = noise |

---

## 12. What to do with it

1. **Fly again with the camera at 13 cm** (`make sim-circuit`). This file is from the
   old 7 cm position.
2. **Check the new summary:** about 120+ frames, `compared_px` in the hundreds of
   thousands, `near_px` in the thousands, and note `no_truth_px`.
3. **File it** in the team's measurement layout (`measurements/sweep_depth/<date>_<commit>/`
   plus a line in `history.csv`, see `project/logs/README.md`) and commit it, so later
   changes to `sweep.yaml` can be compared.
4. **Report** RMSE (near/mid/far), bias, median error, coverage and false alarms
   together, with the conditions: room_world (no walls), camera 13 cm / 1.5 cm / 20°
   up, one flight, sweeps only on the straight sides.
